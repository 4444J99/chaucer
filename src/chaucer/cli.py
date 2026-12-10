"""Command line: transcribe, scan, corpus ingest/failure causes/triage/render, practice-sheet,
manifest, tale orders, apparatus, variant readings, passage validation, reconstruction,
glossary, vocabulary study lists per tale, sources and analogues of the tales, rhyme index,
metrical profile, the cited IPA line for every corpus line, the status of the whole project, and
the consistency of the corpus with its glossary, rhyme index and scansion reports."""

from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import sys
from pathlib import Path
from typing import Any

from . import __version__
from . import apparatus as apparatus_mod
from . import collation as collation_mod
from . import compose as compose_mod
from . import consistency as consistency_mod
from . import corpus as corpus_mod
from . import couplets as couplets_mod
from . import course as course_mod
from . import daily as daily_mod
from . import failures as failures_mod
from . import forms as forms_mod
from . import fulltale as fulltale_mod
from . import glossary as glossary_mod
from . import manifest as manifest_mod
from . import metrics as metrics_mod
from . import order_filters as filters_mod
from . import orders as orders_mod
from . import practice as practice_mod
from . import printed as printed_mod
from . import pronunciation as pronunciation_mod
from . import reader as reader_mod
from . import reconstruct as reconstruct_mod
from . import regenerate as regenerate_mod
from . import render as render_mod
from . import rhyme as rhyme_mod
from . import scoreboard as scoreboard_mod
from . import site as site_mod
from . import sources as sources_mod
from . import speech as speech_mod
from . import status as status_mod
from . import triage as triage_mod
from . import validation as validation_mod
from . import variants as variants_mod
from . import vocabulary as vocabulary_mod
from .middle_english import entries_from_json, scan_line, transcribe_text, validate

DEFAULT_CORPUS = "corpus/chaucer_gp_skeat.txt"
DEFAULT_DAILY_DIR = "corpus/reconstructions/daily"
DEFAULT_FULL_TALE = "yeoman-knights-servant.outbound-1.full"
FULL_ROOT = "corpus/reconstructions/full"
DEFAULT_FULL_DIR = f"{FULL_ROOT}/2026-12-01"


def _load_lexicon(path: str | None):
    if not path:
        return None
    return entries_from_json(json.loads(Path(path).read_text("utf-8")))


def _cmd_transcribe(args: argparse.Namespace) -> int:
    lexicon = _load_lexicon(args.lexicon)
    for spelling, ipa in transcribe_text(args.text, lexicon):
        print(f"{spelling}\t{ipa}")
    return 0


def _cmd_scan(args: argparse.Namespace) -> int:
    lexicon = _load_lexicon(args.lexicon)
    status = 0
    for line in args.lines:
        scan = scan_line(line, lexicon)
        result = validate(scan)
        verdict = f"ok ({result.kind})" if result.ok else "FAIL: " + "; ".join(result.reasons)
        print(f"{scan.syllables:>2}  {verdict}  | {line}")
        for word, final_e in scan.final_e_report():
            print(f"      -e  {word}: {final_e}")
        if not result.ok:
            status = 1
            diagnosis = failures_mod.diagnose(line, lexicon=lexicon)
            assert diagnosis is not None
            print(f"      cause  {diagnosis.cause}: " + "; ".join(diagnosis.evidence))
            if diagnosis.recognised:
                print(f"      note   {failures_mod.NOTES[diagnosis.cause]}")
    return status


def _cause_order(cause: str) -> int:
    return failures_mod.CAUSES.index(cause)


def _cmd_failure_causes(args: argparse.Namespace) -> int:
    lexicon = _load_lexicon(args.lexicon)
    if args.cause and args.cause not in failures_mod.CAUSES:
        print(
            f"failure-causes: unknown cause {args.cause!r}; expected one of "
            f"{', '.join(failures_mod.CAUSES)}",
            file=sys.stderr,
        )
        return 2
    texts: dict[str, Any] = {}
    basenames = [Path(name).name for name in args.paths]
    for name in args.paths:
        try:
            report = corpus_mod.ingest_file(Path(name), lexicon)
        except (OSError, corpus_mod.CorpusError) as exc:
            print(f"failure-causes: {exc}", file=sys.stderr)
            return 2
        lines = {r["ref"]: r for r in report["lines"]}
        causes = {
            c: {
                **entry,
                "lines": [
                    {
                        "ref": ref,
                        "text": lines[ref]["text"],
                        "syllables": lines[ref]["syllables"],
                        "evidence": lines[ref]["cause"]["evidence"],
                    }
                    for ref in entry["refs"]
                ],
            }
            for c, entry in sorted(report["causes"].items(), key=lambda kv: _cause_order(kv[0]))
            if not args.cause or c == args.cause
        }
        basename = Path(name).name
        key = str(Path(name)) if basenames.count(basename) > 1 else basename
        texts[key] = {"summary": report["summary"], "causes": causes}
    if args.format == "json":
        sys.stdout.write(json.dumps(texts, indent=2, ensure_ascii=False) + "\n")
        return 0
    out: list[str] = []
    for file, data in texts.items():
        s = data["summary"]
        out.append(
            f"{file}: {s['passed']}/{s['total']} pass; {s['failed']} fail, of which "
            f"{s['recognised']} headless or broken-backed (valid): {s['valid']} valid lines"
        )
        for c, entry in data["causes"].items():
            out.append(f"  {c:<14}{entry['count']:>5}  {entry['description']}")
        if args.list:
            for c, entry in data["causes"].items():
                if entry["lines"]:
                    out.append(f"  -- {c}")
                for line in entry["lines"]:
                    out.append(f"    {line['ref']:<10}{line['syllables']:>3}  {line['text']}")
                    out.append(f"{'':16}{'; '.join(line['evidence'])}")
    print("\n".join(out))
    return 0


def check_fixture_file(path: Path) -> list[str]:
    """Run a scansion fixture file; return one failure message per mismatch."""
    data = json.loads(path.read_text("utf-8"))
    failures: list[str] = []
    for case in data["lines"]:
        lexicon = entries_from_json(case.get("lexicon", {}))
        scan = scan_line(case["text"], lexicon)
        result = validate(scan)
        label = f"line {case['n']}"
        if scan.syllables != case["syllables"]:
            failures.append(f"{label}: syllables {scan.syllables} != {case['syllables']}")
        if result.kind != case["kind"]:
            failures.append(f"{label}: kind {result.kind!r} != {case['kind']!r}")
        report = [list(pair) for pair in scan.final_e_report()]
        if report != case["final_e"]:
            failures.append(f"{label}: final -e {report} != {case['final_e']}")
    return failures


def _cmd_check_fixtures(args: argparse.Namespace) -> int:
    status = 0
    for name in args.paths:
        failures = check_fixture_file(Path(name))
        if failures:
            status = 1
            print(f"{name}: FAIL")
            for failure in failures:
                print(f"  {failure}")
        else:
            print(f"{name}: ok")
    return status


def _cmd_ingest_corpus(args: argparse.Namespace) -> int:
    lexicon = _load_lexicon(args.lexicon)
    try:
        report = corpus_mod.ingest_file(Path(args.path), lexicon)
    except (OSError, corpus_mod.CorpusError) as exc:
        print(f"ingest-corpus: {exc}", file=sys.stderr)
        return 2
    text = corpus_mod.dumps(report)
    if args.output:
        Path(args.output).write_text(text, "utf-8")
    else:
        sys.stdout.write(text)
    summary = report["summary"]
    print(
        f"{summary['passed']}/{summary['total']} lines pass ({summary['pass_rate']:.2%}); "
        f"{summary['recognised']} more are headless or broken-backed (valid)",
        file=sys.stderr,
    )
    exact_rate = summary["passed"] / summary["total"]  # the report's pass_rate is rounded
    if args.min_pass_rate is not None and exact_rate < args.min_pass_rate:
        print(f"pass rate below --min-pass-rate {args.min_pass_rate}", file=sys.stderr)
        return 1
    return 0


def _cmd_triage_corpus(args: argparse.Namespace) -> int:
    path = Path(args.path)
    if args.top < 1:
        print("triage-corpus: --top must be at least 1", file=sys.stderr)
        return 2
    try:
        report = triage_mod.triage(
            path.read_bytes(), path.name, path.stem, _load_lexicon(args.lexicon), args.top
        )
    except (OSError, corpus_mod.CorpusError) as exc:
        print(f"triage-corpus: {exc}", file=sys.stderr)
        return 2
    text = corpus_mod.dumps(report)
    if args.output:
        Path(args.output).write_text(text, "utf-8")
    else:
        sys.stdout.write(text)
    base = report["baseline"]
    print(
        f"{base['failed']} failing lines; {report['candidates_considered']} candidates",
        file=sys.stderr,
    )
    return 0


def _cmd_render_report(args: argparse.Namespace) -> int:
    try:
        report = json.loads(Path(args.path).read_text("utf-8"))
        page = render_mod.render_report(report, _load_lexicon(args.lexicon))
        if args.output:
            Path(args.output).write_text(page, "utf-8")
    except (OSError, ValueError, KeyError, TypeError, AttributeError) as exc:
        print(f"render-report: {type(exc).__name__}: {exc}", file=sys.stderr)
        return 2
    if not args.output:
        sys.stdout.write(page)
    return 0


def _cmd_practice_sheet(args: argparse.Namespace) -> int:
    path = Path(args.path)
    try:
        lines = corpus_mod.parse_corpus(path.read_bytes(), path.stem)
        chosen = practice_mod.select_lines(lines, args.start, args.count)
        page = practice_mod.render_sheet(
            chosen, path.name, _load_lexicon(args.lexicon), args.per_page
        )
        if args.output:
            Path(args.output).write_text(page, "utf-8")
    except (OSError, ValueError) as exc:  # CorpusError and RenderError are ValueErrors
        print(f"practice-sheet: {type(exc).__name__}: {exc}", file=sys.stderr)
        return 2
    if not args.output:
        sys.stdout.write(page)
    return 0


def _cmd_manifest(args: argparse.Namespace) -> int:
    try:
        manifest = manifest_mod.load(Path(args.path) if args.path else None)
    except manifest_mod.ManifestError as exc:
        print(f"manifest invalid: {exc}", file=sys.stderr)
        return 1
    if args.check:
        print(f"manifest ok: {len(manifest.all_source_ids)} source ids")
    else:
        print(json.dumps(manifest.data, indent=2, ensure_ascii=False))
    return 0


def _cmd_compare_orders(args: argparse.Namespace) -> int:
    try:
        cat_path = Path(args.catalogue) if args.catalogue else None
        catalogue = orders_mod.load_catalogue(cat_path)
        filters = orders_mod.OrderFilter(
            form=args.form,
            verse_form=args.verse_form,
            linguistic_feature=args.linguistic,
            kind=args.kind,
            genre=args.genre,
            completion=args.completion,
            narrative_theme=args.theme,
            roadside_only=args.roadside_only,
        )
        comparison = orders_mod.compare_orders(catalogue, args.orders, filters)
        if args.format == "json":
            rendered = orders_mod.dumps(comparison)
        elif args.format == "html":
            rendered = orders_mod.render_comparison_html(comparison)
        else:
            rendered = orders_mod.format_comparison_text(comparison)
        if args.output:
            Path(args.output).write_text(rendered, "utf-8")
        else:
            sys.stdout.write(rendered)
    except (OSError, orders_mod.OrderError, json.JSONDecodeError) as exc:
        print(f"compare-orders: {type(exc).__name__}: {exc}", file=sys.stderr)
        return 2
    return 0


def _tale_order_filtered(args: argparse.Namespace, catalogue: orders_mod.TaleOrderCatalogue) -> str:
    data = filters_mod.load_filter_data(
        catalogue, Path(args.filter_data) if args.filter_data else None
    )
    if args.list_filters:
        return filters_mod.format_vocabularies_text(catalogue, data)
    filters = filters_mod.FilterSet.from_lists(
        genre=args.genre,
        verse_form=args.verse_form,
        estate=args.estate,
        completeness=args.completeness,
        link=args.link,
    )
    filters_mod.validate_filters(data, filters)
    if args.format == "html":
        return filters_mod.render_filters_html(
            catalogue, data, args.orders or None, filters, args.group_by
        )
    if len(args.orders) == 1:
        view = filters_mod.filter_order(catalogue, data, args.orders[0], filters)
        if args.format == "json":
            return filters_mod.dumps(filters_mod.filtered_order_to_dict(data, view))
        return filters_mod.format_filtered_order_text(data, view, args.group_by)
    if len(args.orders) == 2:
        fdiff = filters_mod.diff_filtered(
            catalogue, data, args.orders[0], args.orders[1], filters, args.group_by
        )
        if args.format == "json":
            return filters_mod.dumps(filters_mod.filtered_diff_to_dict(data, fdiff))
        return filters_mod.format_filtered_diff_text(fdiff)
    raise orders_mod.OrderError(
        "with filters, give one order id to print it or two to compare them "
        "(--format html takes any number, or none for all orders)"
    )


def _cmd_tale_order(args: argparse.Namespace) -> int:
    try:
        cat_path = Path(args.catalogue) if args.catalogue else None
        catalogue = orders_mod.load_catalogue(cat_path)
        filtered = (
            args.list_filters
            or args.annotate
            or args.format == "html"
            or any((args.genre, args.verse_form, args.estate, args.completeness, args.link))
        )
        if filtered:
            rendered = _tale_order_filtered(args, catalogue)
        elif not args.orders:
            width = max(len(oid) for oid in catalogue.orders)
            rendered = "".join(
                f"{order.id:<{width}}  {order.kind:<24}  {order.name}\n"
                for order in catalogue.orders.values()
            )
        elif len(args.orders) == 1:
            if args.format == "json":
                data = orders_mod.order_view_to_dict(catalogue, args.orders[0], args.group_by)
                rendered = json.dumps(data, indent=2, ensure_ascii=False) + "\n"
            else:
                rendered = orders_mod.format_order_text(catalogue, args.orders[0], args.group_by)
        elif len(args.orders) == 2:
            diff = orders_mod.diff_orders(catalogue, args.orders[0], args.orders[1], args.group_by)
            if args.format == "json":
                data = orders_mod.order_diff_to_dict(diff)
                rendered = json.dumps(data, indent=2, ensure_ascii=False) + "\n"
            else:
                rendered = orders_mod.format_diff_text(diff)
        else:
            raise orders_mod.OrderError(
                "give one order id to print it, or two to diff them "
                "(use compare-orders for three or more)"
            )
        if args.output:
            Path(args.output).write_text(rendered, "utf-8")
        else:
            sys.stdout.write(rendered)
    except (OSError, orders_mod.OrderError, json.JSONDecodeError) as exc:
        print(f"tale-order: {type(exc).__name__}: {exc}", file=sys.stderr)
        return 2
    return 0


def _cmd_apparatus(args: argparse.Namespace) -> int:
    try:
        app = apparatus_mod.load_apparatus(Path(args.data) if args.data else None)
        entries = apparatus_mod.select(app, args.entry, args.ref)
        if args.corpus:
            lines = corpus_mod.parse_corpus(Path(args.corpus).read_bytes(), Path(args.corpus).stem)
            for entry in entries:
                apparatus_mod.verify_against_corpus(entry, lines)
        if args.format == "json":
            rendered = apparatus_mod.dumps(app, entries)
        elif args.format == "html":
            rendered = apparatus_mod.render_html(app, entries)
        else:
            rendered = apparatus_mod.format_text(app, entries)
        if args.output:
            Path(args.output).write_text(rendered, "utf-8")
        else:
            sys.stdout.write(rendered)
    except (OSError, ValueError) as exc:  # ApparatusError, CorpusError, JSON errors
        print(f"apparatus: {type(exc).__name__}: {exc}", file=sys.stderr)
        return 2
    return 0


def _reconstruct_inputs(args: argparse.Namespace):
    catalogue = orders_mod.load_catalogue(Path(args.catalogue) if args.catalogue else None)
    data = reconstruct_mod.load_data(catalogue, Path(args.data) if args.data else None)
    return catalogue, data


def _corpus_lines(path: str) -> list[corpus_mod.CorpusLine]:
    return corpus_mod.parse_corpus(Path(path).read_bytes(), Path(path).stem)


def _write(rendered: str, output: str | None) -> None:
    if output:
        Path(output).write_text(rendered, "utf-8")
    else:
        sys.stdout.write(rendered)


def _cmd_reconstruct_plan(args: argparse.Namespace) -> int:
    try:
        catalogue, data = _reconstruct_inputs(args)
        ledger = reconstruct_mod.build_ledger(catalogue, data, args.plan, args.counting, args.order)
        as_dict = reconstruct_mod.ledger_to_dict(catalogue, data, ledger)
        if args.format == "json":
            rendered = reconstruct_mod.dumps(as_dict)
        elif args.format == "html":
            rendered = reconstruct_mod.render_ledger_html(as_dict)
        else:
            rendered = reconstruct_mod.format_ledger_text(as_dict)
        _write(rendered, args.output)
    except (OSError, ValueError, OverflowError) as exc:
        print(f"reconstruct-plan: {type(exc).__name__}: {exc}", file=sys.stderr)
        return 2
    return 0


def _cmd_variants(args: argparse.Namespace) -> int:
    try:
        data = variants_mod.load_variants(Path(args.data) if args.data else None)
        if args.corpus:
            path = Path(args.corpus)
            variants_mod.verify_against_corpus(data, corpus_mod.parse_corpus(path.read_bytes()))
        entries = variants_mod.select(
            data, args.ref, args.witness, args.min_confidence, args.editions_differ
        )
        if args.format == "json":
            rendered = variants_mod.dumps(data, entries)
        else:
            rendered = variants_mod.format_text(data, entries)
        if args.output:
            Path(args.output).write_text(rendered, "utf-8")
        else:
            sys.stdout.write(rendered)
    except (OSError, ValueError) as exc:  # VariantsError, CorpusError
        print(f"variants: {type(exc).__name__}: {exc}", file=sys.stderr)
        return 2
    return 0


def _cmd_collate(args: argparse.Namespace) -> int:
    try:
        path = Path(args.corpus)
        lines = corpus_mod.parse_corpus(path.read_bytes(), path.stem)
        report = collation_mod.build(lines, lexicon=_load_lexicon(args.lexicon))
        ids = collation_mod.select(report, args.ref, args.kind)
        selected_report = collation_mod.filtered(report, ids)
        if args.format == "json":
            rendered = collation_mod.dumps(selected_report)
        elif args.format == "html":
            rendered = collation_mod.render_html(selected_report, reader_mod.CSS, "gp.html")
        else:
            rendered = collation_mod.format_text(report, ids)
        _write(rendered, args.output)
    except (OSError, ValueError) as exc:  # CollationError, CorpusError
        print(f"collate: {type(exc).__name__}: {exc}", file=sys.stderr)
        return 2
    return 0


def _cmd_reconstruct_brief(args: argparse.Namespace) -> int:
    try:
        catalogue, data = _reconstruct_inputs(args)
        lines = _corpus_lines(args.corpus)
        reconstruct_mod.verify_against_corpus(data, lines)
        ledger = reconstruct_mod.build_ledger(catalogue, data, args.plan, args.counting, args.order)
        date = dt.date.fromisoformat(args.date) if args.date else dt.date.today()
        result = reconstruct_mod.brief(catalogue, data, ledger, lines, date)
        if args.format == "json":
            rendered = reconstruct_mod.dumps(result)
        else:
            rendered = reconstruct_mod.format_brief_text(result)
        _write(rendered, args.output)
    except (OSError, ValueError, OverflowError) as exc:
        print(f"reconstruct-brief: {type(exc).__name__}: {exc}", file=sys.stderr)
        return 2
    return 0


def _analogue_sources(args: argparse.Namespace, catalogue, data) -> dict[str, str] | None:
    """Analogue source ids from the composition data; ``None`` if it does not fit custom data."""
    try:
        comp = compose_mod.load_composition(
            catalogue, data, Path(args.composition) if args.composition else None
        )
    except compose_mod.CompositionError as exc:
        if args.composition:
            raise
        print(f"note: analogue sources not resolvable here ({exc})", file=sys.stderr)
        return None
    return compose_mod.analogue_sources(comp)


def _tale_texts(args: argparse.Namespace, comp) -> compose_mod.LazyTexts:
    """The committed corpus texts the tellers' surviving tales are cited in (``--corpus-dir``,
    default the folder of ``--corpus``), each read only when the selected teller needs it."""
    folder = Path(args.corpus_dir) if args.corpus_dir else Path(args.corpus).parent
    return compose_mod.LazyTexts(folder, compose_mod.tale_texts(comp))


def _meter_note(meter: dict | None, form: str) -> str:
    if meter is None:
        return f"no meter gate for {form}"
    return f"{meter['passed']}/{meter['total']} lines scan ({meter['pass_rate']:.2%})"


def _cmd_reconstruct_tale(args: argparse.Namespace) -> int:
    try:
        catalogue, data = _reconstruct_inputs(args)
        comp = compose_mod.load_composition(
            catalogue, data, Path(args.composition) if args.composition else None
        )
        lines = _corpus_lines(args.corpus)
        lexicon = _load_lexicon(args.lexicon)
        ledger = reconstruct_mod.build_ledger(catalogue, data, args.plan, args.counting, args.order)
        pilgrim, slot_id, made_on = args.pilgrim, args.slot, None
        if args.date:
            made_on = dt.date.fromisoformat(args.date)
            _, _, number = reconstruct_mod.day_index(data, ledger, made_on)
            slot = ledger.missing[number - 1]
            if pilgrim is not None and pilgrim != slot.teller.key:
                raise reconstruct_mod.ReconstructionError(
                    f"{made_on} is {slot.id}, not a slot of {pilgrim}"
                )
            if slot_id is not None and slot_id != slot.id:
                raise reconstruct_mod.ReconstructionError(f"{made_on} is {slot.id}, not {slot_id}")
            pilgrim, slot_id = slot.teller.key, slot.id
        if pilgrim is None:
            raise reconstruct_mod.ReconstructionError("give --pilgrim or --date")
        result = compose_mod.reconstruct_tale(
            catalogue,
            data,
            comp,
            ledger,
            lines,
            pilgrim,
            slot_id,
            made_on,
            lexicon,
            _tale_texts(args, comp),
        )
        if args.format == "json":
            rendered = reconstruct_mod.dumps(result)
        elif args.format == "text":
            rendered = compose_mod.format_draft_text(result)
        else:
            rendered = result["file"]
        _write(rendered, args.output)
    except (OSError, ValueError, OverflowError, AttributeError, TypeError) as exc:
        print(f"reconstruct-tale: {type(exc).__name__}: {exc}", file=sys.stderr)
        return 2
    scanned = sum(1 for x in result["lines"] if x["scansion"]["ok"])
    print(
        f"{result['slot']['id']}: {scanned}/{len(result['lines'])} lines scan; "
        f"check-reconstruction: {_meter_note(result['score']['meter'], result['score']['form'])}; "
        f"every line labelled {result['label']}",
        file=sys.stderr,
    )
    return 0


def full_tale_result(
    tale_id: str = DEFAULT_FULL_TALE,
    corpus_dir: Path = Path("corpus"),
    full_path: Path | None = None,
    lexicon_path: str | None = None,
) -> dict:
    """Build a full reconstruction from the packaged data and the committed corpus texts."""
    catalogue = orders_mod.load_catalogue()
    data = reconstruct_mod.load_data(catalogue)
    comp = compose_mod.load_composition(catalogue, data)
    full = fulltale_mod.load_full_tales(comp, full_path)
    sources = sources_mod.load_sources_data(catalogue)
    ledger = reconstruct_mod.build_ledger(catalogue, data, "four-tales", "portraits", None)
    corpus = {
        stem: corpus_mod.parse_corpus((corpus_dir / f"{stem}.txt").read_bytes(), stem)
        for stem in reader_mod.STEMS
    }
    return fulltale_mod.build(
        catalogue,
        data,
        comp,
        full,
        sources,
        ledger,
        corpus["chaucer_gp_skeat"],
        corpus,
        tale_id,
        _load_lexicon(lexicon_path),
    )


def _cmd_reconstruct_full(args: argparse.Namespace) -> int:
    try:
        result = full_tale_result(
            args.tale,
            Path(args.corpus_dir),
            Path(args.data) if args.data else None,
            args.lexicon,
        )
        if args.format == "json":
            _write(fulltale_mod._dumps({k: v for k, v in result.items()}), args.output)
        else:
            out_dir = Path(args.out_dir) if args.out_dir else Path(FULL_ROOT) / result["folder"]
            written = fulltale_mod.write_folder(result, out_dir)
            for path in written:
                print(path)
    except (OSError, ValueError) as exc:
        print(f"reconstruct-full: {type(exc).__name__}: {exc}", file=sys.stderr)
        return 2
    meter = result["check"]["summary"]
    print(
        f"{result['tale']}: {meter['total']} lines, {meter['passed']} scan "
        f"({meter['pass_rate']:.2%}); {len(result['failures'])} fail at least one criterion; "
        f"every line labelled {result['label']}",
        file=sys.stderr,
    )
    return 0


def _cmd_check_couplets(args: argparse.Namespace) -> int:
    try:
        slots = (
            couplets_mod.parse_candidates(Path(args.file).read_text("utf-8")) if args.file else []
        )
        if not slots and not args.partners:
            print("check-couplets: give a candidate file or --partners WORD", file=sys.stderr)
            return 2
        corpus = [
            line
            for stem in reader_mod.STEMS
            for line in corpus_mod.parse_corpus(
                (Path(args.corpus_dir) / f"{stem}.txt").read_bytes(), stem
            )
        ]
        lexicon = _load_lexicon(args.lexicon)
        profile = validation_mod.profile_corpus(corpus, lexicon)
        partners = {w: couplets_mod.rhyme_partners(profile, w) for w in args.partners}
        result = couplets_mod.check_slots(slots, profile, lexicon) if slots else None
    except (OSError, ValueError) as exc:
        print(f"check-couplets: {type(exc).__name__}: {exc}", file=sys.stderr)
        return 2
    if args.format == "json":
        payload = dict(result or {"schema": couplets_mod.SCHEMA, "slots": []})
        payload["partners"] = partners
        _write(couplets_mod.dumps(payload), args.output)
    else:
        text = ""
        if result is not None:
            text = (
                couplets_mod.format_chosen(result)
                if args.chosen
                else couplets_mod.format_text(result)
            )
        for word, found in partners.items():
            text += f"{word}: " + (", ".join(found) if found else "no attested partner") + "\n"
        _write(text, args.output)
    return 1 if result is not None and result["summary"]["unresolved"] else 0


def _cmd_reconstruct(args: argparse.Namespace) -> int:
    if not args.daily:
        print("reconstruct: give --daily (the only mode so far)", file=sys.stderr)
        return 2
    try:
        catalogue, data = _reconstruct_inputs(args)
        comp = compose_mod.load_composition(
            catalogue, data, Path(args.composition) if args.composition else None
        )
        corpus_path = Path(args.corpus)
        corpus_bytes = corpus_path.read_bytes()
        lines = corpus_mod.parse_corpus(corpus_bytes, corpus_path.stem)
        lexicon = _load_lexicon(args.lexicon)
        ledger = reconstruct_mod.build_ledger(catalogue, data, args.plan, args.counting, args.order)
        date = dt.date.fromisoformat(args.date) if args.date else dt.date.today()
        files = daily_mod.daily_run(
            catalogue,
            data,
            comp,
            ledger,
            lines,
            date,
            corpus_path.name,
            hashlib.sha256(corpus_bytes).hexdigest(),
            lexicon,
            _tale_texts(args, comp),
        )
        folder = Path(args.out_dir) / date.isoformat()
        folder.mkdir(parents=True, exist_ok=True)
        for name, content in files.items():
            (folder / name).write_text(content, "utf-8")
    except (OSError, ValueError, OverflowError, AttributeError, TypeError) as exc:
        print(f"reconstruct: {type(exc).__name__}: {exc}", file=sys.stderr)
        return 2
    report = json.loads(files[daily_mod.VALIDATION_FILE])
    meter = report["check"]["summary"]
    scanned = f"{meter['passed']}/{meter['total']} lines scan" if meter else "no meter gate"
    print(
        f"{folder}: {report['slot']} ({scanned}); every line labelled {report['label']}",
        file=sys.stderr,
    )
    if args.min_pass_rate is not None and meter and meter["pass_rate"] < args.min_pass_rate:
        print(f"pass rate below --min-pass-rate {args.min_pass_rate}", file=sys.stderr)
        return 1
    return 0


def _cmd_check_reconstruction(args: argparse.Namespace) -> int:
    if args.min_pass_rate is not None and not 0 <= args.min_pass_rate <= 1:
        print("check-reconstruction: --min-pass-rate must be between 0 and 1", file=sys.stderr)
        return 2
    try:
        catalogue, data = _reconstruct_inputs(args)
        lines = _corpus_lines(args.corpus)
        lexicon = _load_lexicon(args.lexicon)
        extra = _analogue_sources(args, catalogue, data)
    except (OSError, ValueError, AttributeError, TypeError) as exc:
        print(f"check-reconstruction: {type(exc).__name__}: {exc}", file=sys.stderr)
        return 2
    try:
        report = reconstruct_mod.check_reconstruction(
            Path(args.path).read_text("utf-8"), catalogue, data, lines, lexicon, extra
        )
    except (OSError, ValueError) as exc:
        print(f"check-reconstruction: refused: {exc}", file=sys.stderr)
        return 2
    if args.format == "json":
        rendered = reconstruct_mod.dumps(report)
    else:
        out = [f"{report['label']}: {report['slot']} ({report['teller']})"]
        out.append(f"generator: {report['generator']}")
        out.append(f"sources: {', '.join(report['sources'])}")
        out.append(f"form: {report['form']}")
        for line in report["lines"]:
            verdict = (
                f"ok ({line['kind']})" if line["ok"] else "FAIL: " + "; ".join(line["reasons"])
            )
            st = line["stress"]
            fit = "ok" if st["ok"] else ("unaligned" if not st["aligned"] else "MISFIT")
            out.append(f"{line['syllables']:>2}  {verdict}  | {line['text']}")
            out.append(f"    stress {st['pattern']} {fit}: {st['detail']}")
        if report["stress"] is not None:
            st = report["stress"]
            rate = "n/a" if st["fit_rate"] is None else f"{st['fit_rate']:.2%}"
            out.append(
                f"stress: {st['fit']}/{st['aligned']} aligned lines fit ({rate}); "
                f"{st['unaligned']} unaligned (reported, not gated)"
            )
        rendered = "\n".join(out) + "\n"
    try:
        _write(rendered, args.output)
    except OSError as exc:
        print(f"check-reconstruction: cannot write output: {exc}", file=sys.stderr)
        return 2
    summary = report["summary"]
    if summary is None:
        print(
            f"{report['lines_checked']} lines accepted; no meter gate for {report['form']}",
            file=sys.stderr,
        )
        return 0
    print(
        f"{summary['passed']}/{summary['total']} lines pass ({summary['pass_rate']:.2%})",
        file=sys.stderr,
    )
    if args.min_pass_rate is not None and summary["passed"] / summary["total"] < args.min_pass_rate:
        print(f"pass rate below --min-pass-rate {args.min_pass_rate}", file=sys.stderr)
        return 1
    return 0


def _cmd_validate_passage(args: argparse.Namespace) -> int:
    try:
        lexicon = _load_lexicon(args.lexicon)
        corpus_path = Path(args.corpus)
        corpus_bytes = corpus_path.read_bytes()
        profile = validation_mod.profile_corpus(
            corpus_mod.parse_corpus(corpus_bytes, corpus_path.stem), lexicon
        )
        if args.path == "-":
            passage_bytes, stem = sys.stdin.buffer.read(), "passage"
        else:
            passage_bytes, stem = Path(args.path).read_bytes(), Path(args.path).stem
        report = validation_mod.validate_passage(
            corpus_mod.parse_corpus(passage_bytes, stem),
            profile,
            lexicon,
            corpus_path.name,
            hashlib.sha256(corpus_bytes).hexdigest(),
        )
        if args.format == "json":
            rendered = validation_mod.dumps(report)
        else:
            rendered = validation_mod.format_text(report)
        if args.output:
            Path(args.output).write_text(rendered, "utf-8")
        else:
            sys.stdout.write(rendered)
    except (OSError, ValueError) as exc:  # CorpusError, ValidationError, JSON errors
        print(f"validate-passage: {type(exc).__name__}: {exc}", file=sys.stderr)
        return 2
    return 0


def _cmd_read_aloud(args: argparse.Namespace) -> int:
    try:
        seed = glossary_mod.load_seed(Path(args.seed)) if args.seed else None
        paths = [Path(p) for p in args.paths]
        pages = reader_mod.build(paths, Path(args.output), _load_lexicon(args.lexicon), seed=seed)
        texts = [
            (
                reader_mod.SHORT_NAMES.get(p.stem, p.stem),
                corpus_mod.parse_corpus(p.read_bytes(), p.stem),
            )
            for p in paths
        ]
        line_glosses = glossary_mod.literal_gloss_map(
            glossary_mod.build(texts, glossary_mod.load_seed() if seed is None else seed)
        )
    except (OSError, ValueError, AttributeError, TypeError) as exc:
        print(f"read-aloud: {type(exc).__name__}: {exc}", file=sys.stderr)
        return 2
    for stem, lines in texts:
        cov = reader_mod.gloss_coverage(lines, line_glosses)
        total = cov["total_lines"]
        share = f"{cov['glossed_lines'] / total:.2%}" if total else "0.00%"
        print(
            f"{stem}: {cov['glossed_lines']}/{total} lines ({share}) with literal gloss, "
            f"{cov['omitted_lines']} omitted (uncertain word)",
            file=sys.stderr,
        )
    for name in pages:
        print(Path(args.output) / name)
    return 0


def _glossary(paths: list[str], seed: str | None) -> dict:
    texts = []
    for p in paths:
        path = Path(p)
        stem = reader_mod.SHORT_NAMES.get(path.stem, path.stem)
        texts.append((stem, corpus_mod.parse_corpus(path.read_bytes(), path.stem)))
    return glossary_mod.build(texts, glossary_mod.load_seed(Path(seed) if seed else None))


def _cmd_glossary(args: argparse.Namespace) -> int:
    try:
        g = _glossary(args.paths, args.seed)
        out = Path(args.output)
        out.mkdir(parents=True, exist_ok=True)
        (out / "glossary.json").write_text(glossary_mod.dumps(g), "utf-8")
        for p in args.paths:
            path = Path(p)
            stem = reader_mod.SHORT_NAMES.get(path.stem, path.stem)
            title = reader_mod.TITLES.get(path.stem, path.stem)
            page = glossary_mod.render_text_glossary(g, stem, title)
            (out / f"{stem}.html").write_text(page, "utf-8")
    except (OSError, ValueError) as exc:
        print(f"glossary: {type(exc).__name__}: {exc}", file=sys.stderr)
        return 2
    cov = g["coverage"]["all"]
    print(
        f"{cov['glossed_forms']}/{cov['forms']} forms ({cov['form_share']:.2%}), "
        f"{cov['glossed_tokens']}/{cov['tokens']} tokens ({cov['token_share']:.2%}) glossed; "
        f"the rest are marked '{glossary_mod.UNVERIFIED}'",
        file=sys.stderr,
    )
    return 0


def _vocabulary(paths: list[str], seed: str | None, order: str) -> dict:
    """Study lists for ``paths``. Troilus I and the short poems are in no tale order: when one is
    given, every committed Tales text beside it is read first (in ``order``), then the texts of
    ``vocabulary.OTHER_SEQUENCE`` in turn, and the result keeps only the texts asked for."""
    given = [Path(p) for p in paths]
    for path in given:
        if path.stem not in status_mod.CORPUS_WORKS and path.stem not in reader_mod.OTHER_STEMS:
            raise vocabulary_mod.VocabularyError(
                f"{path}: no catalogue works are recorded for this text, so no order can place it"
            )
    others = [p for p in given if p.stem in reader_mod.OTHER_STEMS]
    read = list(given)
    after: tuple[str, ...] = ()
    if others:
        folder = others[0].parent
        # a Tales text given explicitly is read from where it was given; the rest from beside
        # the first of Troilus and the short poems
        named = {p.stem: p for p in given if p.stem in reader_mod.STEMS}
        tales = [named.get(stem, folder / f"{stem}.txt") for stem in reader_mod.STEMS]
        by_name = {reader_mod.OTHER_STEMS[p.stem]: p for p in others}
        other_stems = {short: stem for stem, short in reader_mod.OTHER_STEMS.items()}
        after = vocabulary_mod.OTHER_SEQUENCE
        read = tales + [by_name.get(t, folder / f"{other_stems[t]}.txt") for t in after]
    works_by_text: dict[str, tuple[str, ...]] = {}
    titles: dict[str, str] = {}
    for path in read:
        stem = reader_mod.SHORT_NAMES.get(path.stem, path.stem)
        if path.stem in status_mod.CORPUS_WORKS:
            works_by_text[stem] = status_mod.CORPUS_WORKS[path.stem]
        titles[stem] = reader_mod.TITLES.get(path.stem, path.stem)
    vocab = vocabulary_mod.build(
        _glossary([str(p) for p in read], seed),
        orders_mod.load_catalogue(),
        order,
        works_by_text,
        titles,
        after,
    )
    if not others:
        return vocab
    return vocabulary_mod.select(vocab, [reader_mod.SHORT_NAMES[p.stem] for p in given])


def _cmd_vocabulary(args: argparse.Namespace) -> int:
    try:
        vocab = _vocabulary(args.paths, args.seed, args.order)
        if args.format == "text":
            sys.stdout.write(vocabulary_mod.format_text(vocab, args.top))
            return 0
        if args.format == "json":
            sys.stdout.write(vocabulary_mod.dumps(vocab))
            return 0
        out = Path(args.output)
        out.mkdir(parents=True, exist_ok=True)
        (out / "vocabulary.json").write_text(vocabulary_mod.dumps(vocab), "utf-8")
        (out / "index.html").write_text(vocabulary_mod.render_index(vocab), "utf-8")
        for t in vocab["texts"]:
            page = vocabulary_mod.render_text_page(vocab, t["text"])
            (out / f"{t['text']}.html").write_text(page, "utf-8")
            (out / f"{t['text']}.tsv").write_text(vocabulary_mod.render_tsv(t), "utf-8")
    except (OSError, ValueError) as exc:  # OrderError, VocabularyError, GlossaryError
        print(f"vocabulary: {type(exc).__name__}: {exc}", file=sys.stderr)
        return 2
    print(
        f"{len(vocab['texts'])} study lists in the {vocab['order']['id']} order, "
        f"{sum(t['new_forms'] for t in vocab['texts'])} forms in all",
        file=sys.stderr,
    )
    return 0


def _cmd_gloss(args: argparse.Namespace) -> int:
    try:
        g = _glossary(args.corpus, args.seed)
    except (OSError, ValueError) as exc:
        print(f"gloss: {type(exc).__name__}: {exc}", file=sys.stderr)
        return 2
    status = 0
    found = []
    for word in args.words:
        entry = glossary_mod.lookup(g, word)
        if entry is None:
            print(f"{word}: not in the corpus", file=sys.stderr)
            status = 1
        else:
            found.append(entry)
    if args.format == "json":  # always one JSON array, one entry per word found
        sys.stdout.write(json.dumps(found, ensure_ascii=False, indent=1) + "\n")
    else:
        sys.stdout.write("".join(glossary_mod.format_entry(e) for e in found))
    return status


def _emit(text: str, output: str | None) -> None:
    if output:
        Path(output).write_text(text, "utf-8")
    else:
        sys.stdout.write(text)


def _cmd_sources(args: argparse.Namespace) -> int:
    try:
        data = sources_mod.load_sources_data(path=args.data)
        if args.check:
            lines = sources_mod.corpus_lines(args.corpus)
            problems = (
                sources_mod.check_quotations(data, lines)
                + sources_mod.check_link_silence(data, lines)
                + sources_mod.check_portraits(data, lines)
            )
            checks = printed_mod.load_checks()
            raw = (
                json.loads(Path(args.data).read_text("utf-8"))
                if args.data
                else printed_mod.load_data_file("sources_analogues")
            )
            problems += printed_mod.check_excerpts(checks, args.printed_root)
            problems += printed_mod.check_targets(
                checks, printed_mod.load_data_file("tale_orders"), raw
            )
            for problem in problems:
                print(problem, file=sys.stderr)
            n = sum(1 for _ in data.quotations())
            s = printed_mod.summary(checks)
            print(
                f"{n} corpus quotations, {s['quotations']} printed-volume quotations in "
                f"{s['checks']} checks, {len(problems)} problem(s)",
                file=sys.stderr,
            )
            return 1 if problems else 0
        view = sources_mod.select(
            data,
            args.tales,
            relationships=args.relationship or (),
            languages=args.language or (),
            certain_only=args.certain_only,
        )
        if args.format == "json":
            text = sources_mod.dumps(sources_mod.view_to_dict(data, view))
        else:
            text = sources_mod.format_view_text(data, view)
        _emit(text, args.output)
    except (OSError, ValueError) as exc:
        print(f"sources: {type(exc).__name__}: {exc}", file=sys.stderr)
        return 2
    return 0


def _cmd_pilgrim_evidence(args: argparse.Namespace) -> int:
    try:
        data = sources_mod.load_sources_data(path=args.data)
        found = sources_mod.find_pilgrims(data, args.names)
        if args.format == "json":
            text = sources_mod.dumps(sources_mod.pilgrims_to_dict(found))
        else:
            text = sources_mod.format_pilgrims_text(found)
        _emit(text, args.output)
    except (OSError, ValueError) as exc:
        print(f"pilgrim-evidence: {type(exc).__name__}: {exc}", file=sys.stderr)
        return 2
    return 0


def _report_site_check(result: site_mod.CheckResult, where: str) -> int:
    for problem in result.problems:
        print(problem, file=sys.stderr)
    print(
        f"{where}: {result.files} files, {result.pages} pages, {result.links} links checked, "
        f"{len(result.problems)} problems"
    )
    return 0 if result.ok else 1


def _cmd_build_site(args: argparse.Namespace) -> int:
    try:
        files = site_mod.build(args.root)
        site_mod.write(files, args.output)
    except (OSError, ValueError, KeyError) as exc:
        print(f"build-site: {type(exc).__name__}: {exc}", file=sys.stderr)
        return 2
    total = sum(len(b) for b in files.values())
    print(f"build-site: wrote {len(files)} files ({total:,} bytes) to {args.output}")
    if args.no_check:
        return 0
    return _report_site_check(site_mod.check(args.output), f"{args.output}/index.html")


def _cmd_check_site(args: argparse.Namespace) -> int:
    return _report_site_check(site_mod.check(args.site), args.site)


def _cmd_course(args: argparse.Namespace) -> int:
    try:
        seed = glossary_mod.load_seed(Path(args.seed)) if args.seed else None
        lexicon = _load_lexicon(args.lexicon)
        spec = course_mod.text_spec(args.text)
        output = args.output or spec.output
        course = course_mod.build(
            args.corpus, args.report, lexicon, seed, args.max_lines, text=args.text
        )
        if args.format == "json":
            _emit(course_mod.dumps(course), None)
            return 0
        course_mod.write(course_mod.render(course, lexicon), output)
    except (OSError, ValueError, KeyError) as exc:
        print(f"course: {type(exc).__name__}: {exc}", file=sys.stderr)
        return 2
    t = course["totals"]
    print(
        f"course: {t['lessons']} lessons over {t['lines']} lines, {t['questions']} questions; "
        f"wrote {output}"
    )
    return 0


def _cmd_status(args: argparse.Namespace) -> int:
    try:
        status = status_mod.build_status(args.root)
        if args.format == "json":
            text = status_mod.dumps(status)
        elif args.format == "markdown" or (args.output and args.output.endswith(".md")):
            text = status_mod.render_markdown(status)
        else:
            text = status_mod.format_text(status)
        _emit(text, args.output)
    except (OSError, ValueError, KeyError) as exc:
        print(f"status: {type(exc).__name__}: {exc}", file=sys.stderr)
        return 2
    return 0


def _cmd_scoreboard(args: argparse.Namespace) -> int:
    try:
        root = Path(args.root)
        ctx = scoreboard_mod.load_context(root / "corpus", _load_lexicon(args.lexicon))
        board = scoreboard_mod.build(root, ctx)
        if args.format == "json":
            text = scoreboard_mod.dumps(board)
        elif args.format == "text" or (args.format is None and not args.output):
            text = scoreboard_mod.format_text(board)
        else:
            text = scoreboard_mod.render_markdown(board)
        _emit(text, args.output)
    except (OSError, ValueError, KeyError) as exc:
        print(f"scoreboard: {type(exc).__name__}: {exc}", file=sys.stderr)
        return 2
    return 0


def _cmd_consistency(args: argparse.Namespace) -> int:
    try:
        root = Path(args.root)
        data = consistency_mod.load(root, reader_mod.SHORT_NAMES)
        if args.write_unglossed:
            data.unglossed = consistency_mod.unglossed(data)
            path = root / consistency_mod.UNGLOSSED
            path.write_text(consistency_mod.dumps(data.unglossed), "utf-8")
        result = consistency_mod.run(data)
    except (OSError, ValueError, KeyError) as exc:
        print(f"consistency: {type(exc).__name__}: {exc}", file=sys.stderr)
        return 2
    if args.format == "json":
        sys.stdout.write(consistency_mod.dumps(result))
    else:
        sys.stdout.write(consistency_mod.format_summary(result, args.limit))
    return 1 if result["problems"] else 0


def _rhyme_index(paths: list[str], lexicon: str | None) -> dict:
    texts = []
    for p in paths:
        path = Path(p)
        stem = reader_mod.SHORT_NAMES.get(path.stem, path.stem)
        texts.append((stem, corpus_mod.parse_corpus(path.read_bytes(), path.stem)))
    return rhyme_mod.build(texts, _load_lexicon(lexicon))


def _rhyme_titles(paths: list[str]) -> dict[str, str]:
    out = {}
    for p in paths:
        stem = Path(p).stem
        out[reader_mod.SHORT_NAMES.get(stem, stem)] = reader_mod.TITLES.get(stem, stem)
    return out


def _cmd_rhyme_index(args: argparse.Namespace) -> int:
    try:
        index = _rhyme_index(args.paths, args.lexicon)
        out = Path(args.output)
        out.mkdir(parents=True, exist_ok=True)
        (out / "rhyme_index.json").write_text(rhyme_mod.dumps(index), "utf-8")
        stems = {Path(p).stem for p in args.paths}
        work = "" if stems <= set(reader_mod.STEMS) else "Chaucer"
        page = rhyme_mod.render_html(index, _rhyme_titles(args.paths), work=work)
        (out / "index.html").write_text(page, "utf-8")
    except (OSError, ValueError) as exc:
        print(f"rhyme-index: {type(exc).__name__}: {exc}", file=sys.stderr)
        return 2
    s = index["summary"]["all"]
    c = index["lexicon_check"]["counts"]
    print(
        f"{s['pairs']} rhyme pairs, {s['sounds']} sounds: {s['feminine']} feminine, "
        f"{s['masculine']} masculine, {s['e_dependent']} rhyme only with a final -e read the "
        f"other way, {s['no_ipa_rhyme']} not matched by the transcription; lexicon final -e: "
        f"{c['agrees']} agree, {c['conflicts']} conflict, {c['no rhyme evidence']} untested",
        file=sys.stderr,
    )
    return 0


def _metrical_profile(paths: list[str], lexicon: str | None) -> tuple[dict, dict[str, str]]:
    texts = []
    titles = {}
    for p in paths:
        path = Path(p)
        stem = reader_mod.SHORT_NAMES.get(path.stem, path.stem)
        data = path.read_bytes()
        report_path = path.with_name(f"{path.stem}.report.json")
        report = json.loads(report_path.read_text("utf-8"))
        texts.append((stem, corpus_mod.parse_corpus(data, path.stem), report, data))
        titles[stem] = reader_mod.TITLES.get(path.stem, path.stem)
    return metrics_mod.build(texts, _load_lexicon(lexicon)), titles


def _cmd_metrical_profile(args: argparse.Namespace) -> int:
    try:
        profile, titles = _metrical_profile(args.paths, args.lexicon)
        if args.format == "text":
            sys.stdout.write(metrics_mod.format_text(profile, titles))
            return 0
        if args.format == "json":
            sys.stdout.write(metrics_mod.dumps(profile))
            return 0
        out = Path(args.output)
        out.mkdir(parents=True, exist_ok=True)
        (out / "metrical_profile.json").write_text(metrics_mod.dumps(profile), "utf-8")
        (out / "index.html").write_text(metrics_mod.render_html(profile, titles), "utf-8")
    except (OSError, ValueError, KeyError) as exc:
        print(f"metrical-profile: {type(exc).__name__}: {exc}", file=sys.stderr)
        return 2
    m = profile["corpus"]["metrics"]
    print(
        f"{len(profile['texts'])} texts, {profile['corpus']['verse_lines']} verse lines: "
        + ", ".join(
            f"{k} {100 * value:.2f}%" if (value := m[k]["value"]) is not None else f"{k} n/a"
            for k in metrics_mod.KEYS
        ),
        file=sys.stderr,
    )
    return 0


def _pronunciation(paths: list[str], lexicon: str | None) -> dict:
    texts = []
    for p in paths:
        path = Path(p)
        stem = reader_mod.SHORT_NAMES.get(path.stem, path.stem)
        data = path.read_bytes()
        prose = corpus_mod.parse_prose(data, path.stem)
        try:
            verse = corpus_mod.parse_corpus(data, path.stem)
        except corpus_mod.CorpusError as exc:
            if not prose or "no verse lines" not in str(exc):
                raise
            verse = []
        texts.append((stem, reader_mod.TITLES.get(path.stem, path.stem), verse, prose, data))
    return pronunciation_mod.build(texts, _load_lexicon(lexicon))


def _print_line(li: pronunciation_mod.LineIPA) -> None:
    print(f"{li.ipa}  [{li.metre}, {li.status}]")
    for w in li.words:
        print(f"  {w.word}\t{w.ipa}\t{', '.join(w.rules) or '-'}")
    for kind, detail in li.conflicts:
        print(f"  conflict {kind}: {detail}")


def _cmd_pronounce(args: argparse.Namespace) -> int:
    try:
        if args.line is not None:
            lexicon = _load_lexicon(args.lexicon)
            for text in args.line:
                _print_line(pronunciation_mod.transcribe_line(text, lexicon, feet=args.feet))
            return 0
        built = _pronunciation(args.paths, args.lexicon)
        report = built["report"]
        if args.format == "json":
            sys.stdout.write(pronunciation_mod.dumps(report))
            return 0
        if args.format == "text":
            sys.stdout.write(pronunciation_mod.render_markdown(report))
            return 0
        out = Path(args.output)
        out.mkdir(parents=True, exist_ok=True)
        if "conflicts" in built["lines"]:
            raise pronunciation_mod.PronunciationError(
                "text id 'conflicts' is reserved for the conflict table"
            )
        for text_id, lines in built["lines"].items():
            (out / f"{text_id}.tsv").write_text(pronunciation_mod.text_tsv(text_id, lines), "utf-8")
        (out / "conflicts.tsv").write_text(pronunciation_mod.conflicts_tsv(built["lines"]), "utf-8")
        (out / "pronunciation_report.json").write_text(pronunciation_mod.dumps(report), "utf-8")
        (out / "report.md").write_text(pronunciation_mod.render_markdown(report), "utf-8")
    except (OSError, ValueError, KeyError) as exc:
        print(f"pronounce: {type(exc).__name__}: {exc}", file=sys.stderr)
        return 2
    c = report["corpus"]
    print(
        f"{len(report['texts'])} texts, {c['lines']} lines: {c['covered']} covered "
        f"({100 * c['covered_share']:.2f}%); conflicts "
        + ", ".join(f"{k} {v}" for k, v in c["conflicts"].items()),
        file=sys.stderr,
    )
    return 0


def _cmd_compare_forms(args: argparse.Namespace) -> int:
    try:
        texts = []
        for p in args.paths:
            path = Path(p)
            data = path.read_bytes()
            report_path = path.with_name(f"{path.stem}.report.json")
            report = json.loads(report_path.read_text("utf-8"))
            stem = reader_mod.SHORT_NAMES.get(path.stem, path.stem)
            texts.append((stem, corpus_mod.parse_corpus(data, path.stem), report, data))
        profile = forms_mod.build(texts, _load_lexicon(args.lexicon))
        if args.format == "json":
            sys.stdout.write(forms_mod.dumps(profile))
            return 0
        if args.format == "text":
            sys.stdout.write(forms_mod.render_markdown(profile))
            return 0
        out = Path(args.output)
        out.mkdir(parents=True, exist_ok=True)
        (out / "forms_profile.json").write_text(forms_mod.dumps(profile), "utf-8")
        (out / "index.html").write_text(forms_mod.render(profile), "utf-8")
        (out / "report.md").write_text(forms_mod.render_markdown(profile), "utf-8")
    except (OSError, ValueError, KeyError) as exc:
        print(f"compare-forms: {type(exc).__name__}: {exc}", file=sys.stderr)
        return 2
    print(
        f"{len(profile['groups'])} groups, {profile['corpus']['verse_lines']} verse lines: "
        + ", ".join(f"{g} {profile['by_group'][g]['verse_lines']}" for g in profile["groups"]),
        file=sys.stderr,
    )
    return 0


def _cmd_rhymes(args: argparse.Namespace) -> int:
    try:
        index = _rhyme_index(args.corpus, args.lexicon)
    except (OSError, ValueError) as exc:
        print(f"rhymes: {type(exc).__name__}: {exc}", file=sys.stderr)
        return 2
    status = 0
    found = []
    for word in args.words:
        entry = rhyme_mod.lookup(index, word)
        if entry is None:
            print(f"{word}: not a rhyme word in the corpus", file=sys.stderr)
            status = 1
        else:
            found.append(entry)
    if args.format == "json":
        sys.stdout.write(json.dumps(found, ensure_ascii=False, indent=1) + "\n")
    else:
        sys.stdout.write("".join(rhyme_mod.format_lookup(e) for e in found))
    return status


def _cmd_rhyme_evidence(args: argparse.Namespace) -> int:
    try:
        index = _rhyme_index(args.corpus, args.lexicon)
    except (OSError, ValueError) as exc:
        print(f"rhyme-evidence: {type(exc).__name__}: {exc}", file=sys.stderr)
        return 2
    check = index["lexicon_check"]
    if args.format == "json":
        sys.stdout.write(json.dumps(check, ensure_ascii=False, indent=1) + "\n")
    else:
        sys.stdout.write(rhyme_mod.format_check(check))
    return 0


def _cmd_speak(args: argparse.Namespace) -> int:
    try:
        Path(args.output).write_bytes(speech_mod.speak(args.text, _load_lexicon(args.lexicon)))
    except (OSError, ValueError, AttributeError, TypeError) as exc:
        print(f"speak: {type(exc).__name__}: {exc}", file=sys.stderr)
        return 2
    print(speech_mod.NOTICE, file=sys.stderr)
    return 0


def _cmd_regenerate(args: argparse.Namespace) -> int:
    if args.list:
        print(regenerate_mod.render_table(regenerate_mod.steps(args.root)), end="")
        return 0

    def progress(name: str) -> None:
        print(f"regenerate: {name}", file=sys.stderr)

    try:
        result = regenerate_mod.run(args.root, write=not args.check, progress=progress)
    except (OSError, ValueError, KeyError, regenerate_mod.RegenerateError) as exc:
        print(f"regenerate: {type(exc).__name__}: {exc}", file=sys.stderr)
        return 2
    for line in result.lines():
        print(line)
    n = len(result.lines())
    if args.check:
        print(f"regenerate --check: {n} file(s) differ from a fresh build")
        return 0 if result.ok else 1
    print(f"regenerate: {n} file(s) written or removed")
    return 0


def build_parser() -> argparse.ArgumentParser:
    """Build the argument parser for the ``chaucer`` command."""
    parser = argparse.ArgumentParser(prog="chaucer", description=__doc__)
    parser.add_argument(
        "--version", action="version", version=f"chaucer {__version__}", help="print the version"
    )
    sub = parser.add_subparsers(dest="command", required=True)

    t = sub.add_parser("transcribe", help="Middle English text to syllabified IPA")
    t.add_argument("text")
    t.add_argument("--lexicon", help="JSON file of extra lexicon entries")
    t.set_defaults(func=_cmd_transcribe)

    s = sub.add_parser("scan", help="scan and validate lines for final -e behaviour")
    s.add_argument("lines", nargs="+")
    s.add_argument("--lexicon", help="JSON file of extra lexicon entries")
    s.set_defaults(func=_cmd_scan)

    c = sub.add_parser(
        "check-fixtures", help="verify scansion fixture files (n, text, syllables, kind, final_e)"
    )
    c.add_argument("paths", nargs="+")
    c.set_defaults(func=_cmd_check_fixtures)

    i = sub.add_parser(
        "ingest-corpus",
        help="validate a file of verse lines (ref<TAB>text) and write a JSON report",
    )
    i.add_argument("path")
    i.add_argument("--output", "-o", help="write the report here instead of stdout")
    i.add_argument("--lexicon", help="JSON file of extra lexicon entries")
    i.add_argument(
        "--min-pass-rate",
        type=float,
        help="exit 1 if the pass rate (0-1) is lower; otherwise failures leave the exit code 0",
    )
    i.set_defaults(func=_cmd_ingest_corpus)

    fc = sub.add_parser(
        "failure-causes",
        help="classify every failing line of corpus files by cause (final -e, elision, ...)",
    )
    fc.add_argument("paths", nargs="+", help="corpus files (ref<TAB>text rows)")
    fc.add_argument("--cause", help="only this cause: " + ", ".join(failures_mod.CAUSES))
    fc.add_argument("--list", action="store_true", help="list the lines under each cause")
    fc.add_argument("--format", choices=("text", "json"), default="text")
    fc.add_argument("--lexicon", help="JSON file of extra lexicon entries")
    fc.set_defaults(func=_cmd_failure_causes)

    tr = sub.add_parser(
        "triage-corpus",
        help="rank lexicon changes (syncope, no final -e) by net corpus lines fixed",
    )
    tr.add_argument("path")
    tr.add_argument("--output", "-o", help="write the triage here instead of stdout")
    tr.add_argument("--lexicon", help="JSON file of extra lexicon entries")
    tr.add_argument("--top", type=int, default=40, help="candidates to keep (default 40)")
    tr.set_defaults(func=_cmd_triage_corpus)

    r = sub.add_parser(
        "render-report", help="render an ingest-corpus report as a self-contained HTML page"
    )
    r.add_argument("path", help="report JSON written by ingest-corpus")
    r.add_argument("--output", "-o", help="write the page here instead of stdout")
    r.add_argument("--lexicon", help="the lexicon the report was made with, if any")
    r.set_defaults(func=_cmd_render_report)

    p = sub.add_parser(
        "practice-sheet",
        help="printable handwriting-practice sheet (ruled rows, tracing model) for verse lines",
    )
    p.add_argument("path", help="corpus file (ref<TAB>text rows)")
    p.add_argument("--start", help="reference of the first line (default: the first line)")
    p.add_argument("--count", type=int, default=12, help="number of lines (default 12)")
    p.add_argument(
        "--per-page",
        type=int,
        default=practice_mod.DEFAULT_LINES_PER_PAGE,
        help="lines per printed page (default 3)",
    )
    p.add_argument("--output", "-o", help="write the page here instead of stdout")
    p.add_argument("--lexicon", help="JSON file of extra lexicon entries")
    p.set_defaults(func=_cmd_practice_sheet)

    m = sub.add_parser("manifest", help="print or validate the source-thread manifest")
    m.add_argument("--path", help="manifest file (default: the packaged manifest)")
    m.add_argument("--check", action="store_true", help="validate only")
    m.set_defaults(func=_cmd_manifest)

    co = sub.add_parser(
        "compare-orders",
        help="compare scholarly Canterbury Tales orders with linguistic and narrative filters",
    )
    co.add_argument("--orders", nargs="+", help="two or more order ids to compare")
    co.add_argument("--catalogue", help="custom tale-orders JSON file")
    co.add_argument("--form", help="linguistic filter: verse or prose")
    co.add_argument("--verse-form", help="linguistic filter: heroic_couplet, rhyme_royal, etc.")
    co.add_argument("--linguistic", help="linguistic filter: dialect or register feature tag")
    co.add_argument("--kind", help="narrative filter: frame or tale")
    co.add_argument("--genre", help="narrative filter: romance, fabliau, hagiography, etc.")
    co.add_argument("--completion", help="narrative filter: complete, unfinished, or interrupted")
    co.add_argument("--theme", help="narrative filter: marriage-group, quitting, etc.")
    co.add_argument(
        "--roadside-only",
        action="store_true",
        help="narrative filter: keep only works with a Kentish roadside marker",
    )
    co.add_argument(
        "--format",
        choices=["text", "json", "html"],
        default="text",
        help="output format (default: text)",
    )
    co.add_argument("--output", "-o", help="write output here instead of stdout")
    co.set_defaults(func=_cmd_compare_orders)

    to = sub.add_parser(
        "tale-order",
        help="print one scholarly tale order, or show exactly where two orders differ",
    )
    to.add_argument(
        "orders",
        nargs="*",
        metavar="ORDER",
        help="no id: list orders; one id: print it; two ids: diff them",
    )
    to.add_argument(
        "--group-by",
        choices=list(orders_mod.GROUPINGS),
        default="fragment",
        help="label runs by Ellesmere fragment (I-X) or Chaucer Society group (A-I)",
    )
    to.add_argument("--catalogue", help="custom tale-orders JSON file")
    to.add_argument("--filter-data", help="custom tale-filters JSON file")
    fg = to.add_argument_group(
        "filters",
        "repeat a flag for alternatives (--genre fabliau --genre romance); different flags "
        "must all hold. --list-filters prints every value with its meaning.",
    )
    fg.add_argument("--genre", action="append", help="romance, fabliau, saints-life, sermon, ...")
    fg.add_argument(
        "--verse-form",
        action="append",
        help="rhyming-couplets, rhyme-royal, eight-line-stanza, tail-rhyme, prose",
    )
    fg.add_argument("--estate", action="append", help="teller's estate: nobility, clergy, ...")
    fg.add_argument("--completeness", action="append", help="finished, unfinished or interrupted")
    fg.add_argument(
        "--link",
        action="append",
        help="link evidence in this order: joined, joined-before, joined-after, variant, floating",
    )
    fg.add_argument(
        "--annotate",
        action="store_true",
        help="print classes and links for every work without filtering",
    )
    fg.add_argument("--list-filters", action="store_true", help="list filter values and exit")
    to.add_argument("--format", choices=["text", "json", "html"], default="text")
    to.add_argument("--output", "-o", help="write output here instead of stdout")
    to.set_defaults(func=_cmd_tale_order)

    ap = sub.add_parser(
        "apparatus",
        help="witnesses and editorial decisions for a disputed reading, checked against a corpus",
    )
    ap.add_argument("--entry", help="apparatus entry id (default: all entries)")
    ap.add_argument("--ref", help="select entries covering this corpus ref, e.g. GP.252b")
    ap.add_argument("--data", help="apparatus JSON file (default: packaged)")
    ap.add_argument("--corpus", help="corpus file; the disputed lines must match it exactly")
    ap.add_argument("--format", choices=["text", "json", "html"], default="text")
    ap.add_argument("--output", "-o", help="write output here instead of stdout")
    ap.set_defaults(func=_cmd_apparatus)

    def _reconstruct_common(sp: argparse.ArgumentParser, output: bool = True) -> None:
        sp.add_argument("--plan", default="four-tales", help="four-tales (default) or one-tale")
        sp.add_argument(
            "--counting",
            default="portraits",
            help="portraits (default), one-priest, or portraits-and-canons-yeoman",
        )
        sp.add_argument(
            "--order", help="catalogue order that sets the schedule (default ellesmere)"
        )
        sp.add_argument("--catalogue", help="custom tale-orders JSON file")
        sp.add_argument("--data", help="custom reconstruction JSON file")
        if output:
            sp.add_argument("--output", "-o", help="write output here instead of stdout")

    rp = sub.add_parser(
        "reconstruct-plan",
        help="the Host's-plan slots with no surviving tale, and the one-a-day schedule over them",
    )
    _reconstruct_common(rp)
    rp.add_argument("--format", choices=["text", "json", "html"], default="text")
    rp.set_defaults(func=_cmd_reconstruct_plan)

    rb = sub.add_parser(
        "reconstruct-brief",
        help="the brief for one day's missing tale: portrait, surviving tales, required label",
    )
    _reconstruct_common(rb)
    rb.add_argument("--date", help="YYYY-MM-DD (default: today)")
    rb.add_argument("--corpus", default=DEFAULT_CORPUS, help=f"default {DEFAULT_CORPUS}")
    rb.add_argument("--format", choices=["text", "json"], default="text")
    rb.set_defaults(func=_cmd_reconstruct_brief)

    cr = sub.add_parser(
        "check-reconstruction",
        help="refuse unlabelled or unsourced reconstructions, then scan the lines that pass",
    )
    cr.add_argument("path", help="reconstruction file: '# key: value' header, then verse lines")
    cr.add_argument("--catalogue", help="custom tale-orders JSON file")
    cr.add_argument("--data", help="custom reconstruction JSON file")
    cr.add_argument("--corpus", default=DEFAULT_CORPUS, help=f"default {DEFAULT_CORPUS}")
    cr.add_argument("--lexicon", help="JSON file of extra lexicon entries")
    cr.add_argument("--composition", help="composition JSON whose analogue ids resolve as sources")
    cr.add_argument("--min-pass-rate", type=float, help="exit 1 if the pass rate (0-1) is lower")
    cr.add_argument("--format", choices=["text", "json"], default="text")
    cr.add_argument("--output", "-o", help="write output here instead of stdout")
    cr.set_defaults(func=_cmd_check_reconstruction)

    rt = sub.add_parser(
        "reconstruct-tale",
        help="compose a labelled, scanned draft for any missing slot of the Host's plan",
    )
    _reconstruct_common(rt)
    rt.add_argument("--pilgrim", help="teller key, e.g. plowman (see reconstruct-plan)")
    rt.add_argument("--slot", help="slot id (default: the pilgrim's first missing slot)")
    rt.add_argument("--date", help="YYYY-MM-DD: the slot the schedule gives that day")
    rt.add_argument("--composition", help="custom composition JSON file")
    rt.add_argument("--corpus", default=DEFAULT_CORPUS, help=f"default {DEFAULT_CORPUS}")
    rt.add_argument(
        "--corpus-dir",
        help="folder of the committed corpus texts the surviving tales are cited in "
        "(default: the folder of --corpus)",
    )
    rt.add_argument("--lexicon", help="JSON file of extra lexicon entries")
    rt.add_argument(
        "--format",
        choices=["file", "text", "json"],
        default="file",
        help="file: the reconstruction file (default); text: evidence, plan and verdicts; "
        "json: everything",
    )
    rt.set_defaults(func=_cmd_reconstruct_tale)

    rd = sub.add_parser(
        "reconstruct",
        help="--daily: the day's labelled reconstruction, validated, in a dated folder",
    )
    _reconstruct_common(rd, output=False)
    rd.add_argument(
        "--daily",
        action="store_true",
        help="pick the day's missing slot from the date and write its folder",
    )
    rd.add_argument("--date", help="YYYY-MM-DD (default: today)")
    rd.add_argument(
        "--out-dir",
        default=DEFAULT_DAILY_DIR,
        help=f"parent of the dated folder (default {DEFAULT_DAILY_DIR})",
    )
    rd.add_argument("--composition", help="custom composition JSON file")
    rd.add_argument("--corpus", default=DEFAULT_CORPUS, help=f"default {DEFAULT_CORPUS}")
    rd.add_argument(
        "--corpus-dir",
        help="folder of the committed corpus texts the surviving tales are cited in "
        "(default: the folder of --corpus)",
    )
    rd.add_argument("--lexicon", help="JSON file of extra lexicon entries")
    rd.add_argument("--min-pass-rate", type=float, help="exit 1 if the meter pass rate is lower")
    rd.set_defaults(func=_cmd_reconstruct)

    rf = sub.add_parser(
        "reconstruct-full",
        help="a full-length labelled reconstruction (200+ lines) with evidence, plan, "
        "scansion, validation and every failing line, in a dated folder",
    )
    rf.add_argument("--tale", default=DEFAULT_FULL_TALE, help=f"default {DEFAULT_FULL_TALE}")
    rf.add_argument("--data", help="custom full-tale JSON file")
    rf.add_argument("--corpus-dir", default="corpus", help="folder of the committed corpus texts")
    rf.add_argument("--lexicon", help="JSON file of extra lexicon entries")
    rf.add_argument(
        "--out-dir",
        help=f"folder to write (default {FULL_ROOT}/<the tale's folder>, e.g. {DEFAULT_FULL_DIR})",
    )
    rf.add_argument(
        "--format",
        choices=["folder", "json"],
        default="folder",
        help="folder: write the dated folder (default); json: everything to stdout or -o",
    )
    rf.add_argument("--output", "-o", help="with --format json: write here instead of stdout")
    rf.set_defaults(func=_cmd_reconstruct_full)

    cc = sub.add_parser(
        "check-couplets",
        help="check candidate couplets (several variants per slot) against the corpus gates, "
        "pick the first passing variant per slot, list attested rhyme partners; checks verse, "
        "writes none",
    )
    cc.add_argument("file", nargs="?", help="candidate file: '@ slot' blocks of 'line | line' rows")
    cc.add_argument(
        "--partners",
        action="append",
        default=[],
        metavar="WORD",
        help="list the corpus's attested rhyme partners of WORD (repeatable)",
    )
    cc.add_argument(
        "--chosen",
        action="store_true",
        help="text format: print only the first passing variant of each slot",
    )
    cc.add_argument("--corpus-dir", default="corpus", help="folder of the committed corpus texts")
    cc.add_argument("--lexicon", help="JSON file of extra lexicon entries")
    cc.add_argument("--format", choices=["text", "json"], default="text")
    cc.add_argument("--output", "-o", help="write here instead of stdout")
    cc.set_defaults(func=_cmd_check_couplets)

    va = sub.add_parser(
        "variants",
        help="variant readings per corpus line: manuscripts, editions, quoted evidence",
    )
    va.add_argument("--ref", help="only entries for this corpus ref, e.g. GP.60")
    va.add_argument("--witness", help="only entries citing this siglum or alias, e.g. Hl or Hg")
    va.add_argument(
        "--min-confidence",
        choices=list(variants_mod.CONFIDENCE_ORDER),
        default="low",
        help="drop entries below this confidence (default: keep all)",
    )
    va.add_argument(
        "--editions-differ",
        action="store_true",
        help="only entries where the recorded editions print different readings",
    )
    va.add_argument("--data", help="variants JSON file (default: packaged)")
    va.add_argument("--corpus", help="corpus file; each entry's corpus-edition line must match")
    va.add_argument("--format", choices=["text", "json"], default="text")
    va.add_argument("--output", "-o", help="write output here instead of stdout")
    va.set_defaults(func=_cmd_variants)

    co = sub.add_parser(
        "collate",
        help="Hengwrt against Ellesmere, General Prologue: substantive variants, the corpus "
        "reading, and each variant's effect on scansion and rhyme",
    )
    co.add_argument("--corpus", default="corpus/chaucer_gp_skeat.txt", help="corpus file")
    co.add_argument("--ref", help="only units on this line, e.g. GP.612 (text output)")
    co.add_argument(
        "--kind", choices=list(collation_mod.KINDS), help="only units of this kind (text output)"
    )
    co.add_argument("--lexicon", help="extra lexicon JSON")
    co.add_argument("--format", choices=["text", "json", "html"], default="text")
    co.add_argument("--output", "-o", help="write output here instead of stdout")
    co.set_defaults(func=_cmd_collate)

    vp = sub.add_parser(
        "validate-passage",
        help="score a verse passage on separate evidence criteria against a reference corpus",
    )
    vp.add_argument("path", help="passage file (plain lines or ref<TAB>text rows), or - for stdin")
    vp.add_argument(
        "--corpus",
        default="corpus/chaucer_gp_skeat.txt",
        help="reference corpus (default: corpus/chaucer_gp_skeat.txt)",
    )
    vp.add_argument("--lexicon", help="JSON file of extra lexicon entries")
    vp.add_argument("--format", choices=["text", "json"], default="text")
    vp.add_argument("--output", "-o", help="write output here instead of stdout")
    vp.set_defaults(func=_cmd_validate_passage)

    ra = sub.add_parser(
        "read-aloud",
        help=(
            "static reader pages: IPA, final -e, syllable pattern, verdict, literal gloss "
            "and playback"
        ),
    )
    ra.add_argument("paths", nargs="+", help="corpus files (ref<TAB>text rows)")
    ra.add_argument("--output", "-o", default="corpus/reader", help="output directory")
    ra.add_argument("--lexicon", help="JSON file of extra lexicon entries")
    ra.add_argument("--seed", help="seed glossary TSV (default: packaged)")
    ra.set_defaults(func=_cmd_read_aloud)

    corpora = [f"corpus/{stem}.txt" for stem in reader_mod.STEMS]
    gl = sub.add_parser(
        "glossary", help="glossary of every corpus word form: printable page per text, plus JSON"
    )
    gl.add_argument(
        "paths", nargs="*", default=corpora, help="corpus files (default: every committed text)"
    )
    gl.add_argument("--output", "-o", default="corpus/glossary", help="output directory")
    gl.add_argument("--seed", help="seed glossary TSV (default: packaged)")
    gl.set_defaults(func=_cmd_glossary)

    gs = sub.add_parser("gloss", help="look up words: gloss (if sure) and every line they occur on")
    gs.add_argument("words", nargs="+")
    gs.add_argument(
        "--corpus", nargs="+", default=corpora, help="corpus files (default: every committed text)"
    )
    gs.add_argument("--seed", help="seed glossary TSV (default: packaged)")
    gs.add_argument("--format", choices=["text", "json"], default="text")
    gs.set_defaults(func=_cmd_gloss)

    vo = sub.add_parser(
        "vocabulary",
        help="study list per tale: forms new in a tale order, by frequency, gloss, first line",
    )
    vo.add_argument(
        "paths", nargs="*", default=corpora, help="corpus files (default: every committed text)"
    )
    vo.add_argument(
        "--order",
        default=vocabulary_mod.DEFAULT_ORDER,
        help=f"tale order id from the catalogue (default: {vocabulary_mod.DEFAULT_ORDER})",
    )
    vo.add_argument(
        "--output",
        "-o",
        default="corpus/vocabulary",
        help="output directory (Troilus and the short poems: corpus/other/vocabulary)",
    )
    vo.add_argument("--seed", help="seed glossary TSV (default: packaged)")
    vo.add_argument(
        "--format",
        choices=["files", "text", "json"],
        default="files",
        help="files (default): write JSON, TSV and HTML to --output; text or json: print instead",
    )
    vo.add_argument("--top", type=int, default=10, help="forms shown per text with --format text")
    vo.set_defaults(func=_cmd_vocabulary)

    so = sub.add_parser(
        "sources",
        help="sources and analogues of each tale: author, work, language, date, relationship",
    )
    so.add_argument("tales", nargs="*", help="tale ids, e.g. knight clerk (default: all tales)")
    so.add_argument(
        "--relationship",
        action="append",
        choices=list(sources_mod.RELATIONSHIPS),
        help="only entries with this relationship (repeatable)",
    )
    so.add_argument(
        "--language", action="append", help="only entries whose language contains this text"
    )
    so.add_argument(
        "--certain-only", action="store_true", help="drop entries with anything unverified"
    )
    so.add_argument(
        "--check",
        action="store_true",
        help="check every corpus quotation, the pilgrims' absence from the links, and every "
        "printed-volume check (quotes against corpus/printed/, outcomes against the data) instead",
    )
    so.add_argument(
        "--corpus", nargs="+", default=corpora, help="corpus files for --check (default: all)"
    )
    so.add_argument(
        "--printed-root",
        default=".",
        help="folder holding corpus/printed/, the printed-volume excerpts, for --check",
    )
    so.add_argument("--data", help="sources JSON file (default: packaged)")
    so.add_argument("--format", choices=["text", "json"], default="text")
    so.add_argument("--output", "-o", help="write output here instead of stdout")
    so.set_defaults(func=_cmd_sources)

    pe = sub.add_parser(
        "pilgrim-evidence",
        help="what the General Prologue and the links say about pilgrims who tell no tale",
    )
    pe.add_argument("names", nargs="*", help="part of a pilgrim's name (default: all ten)")
    pe.add_argument("--data", help="sources JSON file (default: packaged)")
    pe.add_argument("--format", choices=["text", "json"], default="text")
    pe.add_argument("--output", "-o", help="write output here instead of stdout")
    pe.set_defaults(func=_cmd_pilgrim_evidence)

    co = sub.add_parser(
        "consistency",
        help="check that corpus, glossary, rhyme index and scansion agree (exit 1 on a problem)",
    )
    co.add_argument("--root", default=".", help="repository root (default: current directory)")
    co.add_argument("--format", choices=["text", "json"], default="text")
    co.add_argument("--limit", type=int, default=20, help="problems shown per check (text)")
    co.add_argument(
        "--write-unglossed",
        action="store_true",
        help=f"rewrite {consistency_mod.UNGLOSSED} (prose forms with no entry) before checking",
    )
    co.set_defaults(func=_cmd_consistency)

    st = sub.add_parser(
        "status",
        help="the state of the whole project, counted from the code and data (docs/STATUS.md)",
    )
    st.add_argument("--root", default=".", help="repository root (default: current directory)")
    st.add_argument(
        "--format",
        choices=["text", "markdown", "json"],
        help="output format (default: text, or markdown when --output ends in .md)",
    )
    st.add_argument("--output", "-o", help="write output here, e.g. docs/STATUS.md")
    st.set_defaults(func=_cmd_status)

    sb = sub.add_parser(
        "scoreboard",
        help="every reconstructed line re-scored: per pilgrim, lines passing and failing by "
        f"reason, and the ten weakest lines ({scoreboard_mod.DEFAULT_OUTPUT})",
    )
    sb.add_argument("--root", default=".", help="repository root (default: current directory)")
    sb.add_argument("--lexicon", help="JSON file of extra lexicon entries")
    sb.add_argument(
        "--format",
        choices=["text", "markdown", "json"],
        help="output format (default: text, or markdown with --output)",
    )
    sb.add_argument(
        "--output", "-o", help=f"write output here, e.g. {scoreboard_mod.DEFAULT_OUTPUT}"
    )
    sb.set_defaults(func=_cmd_scoreboard)

    co = sub.add_parser(
        "course",
        help="a graded reading course through the General Prologue, Knight's, Miller's, Reeve's "
        "or Cook's: printable lessons with new words, pronunciation and metrical points, and "
        "self-check questions",
    )
    co.add_argument(
        "--text",
        choices=list(course_mod.TEXTS),
        default=course_mod.TEXT_ID,
        help="gp: the General Prologue; knt: the Knight's Tale; mil: the Miller's Prologue and "
        "Tale, continuing both earlier courses; rv: the Reeve's Prologue and Tale, continuing all "
        "three; ck: the Cook's Prologue and Tale, continuing all four (default: gp)",
    )
    co.add_argument("--corpus", help="the text's corpus (default: its committed file)")
    co.add_argument("--report", help="its scansion report (default: the committed report)")
    co.add_argument("--output", "-o", help="output directory (default: the text's course dir)")
    co.add_argument(
        "--max-lines",
        type=int,
        default=course_mod.MAX_LINES,
        help=f"longest passage before it is cut (default: {course_mod.MAX_LINES})",
    )
    co.add_argument(
        "--format",
        choices=["html", "json"],
        default="html",
        help="html: write the pages and course.json; json: print the data",
    )
    co.add_argument("--seed", help="glossary seed TSV (default: the packaged seed)")
    co.add_argument("--lexicon", help="extra lexicon entries (JSON)")
    co.set_defaults(func=_cmd_course)

    bs = sub.add_parser(
        "build-site",
        help="one static site of every page (reader, glossary, rhyme index, profiles, sources, "
        "variants, status), offline, then check its links",
    )
    bs.add_argument("--root", default=".", help="repository root (default: current directory)")
    bs.add_argument(
        "--output",
        "-o",
        default=site_mod.DEFAULT_OUTPUT,
        help=f"site directory, replaced on every build (default: {site_mod.DEFAULT_OUTPUT})",
    )
    bs.add_argument("--no-check", action="store_true", help="skip the link check")
    bs.set_defaults(func=_cmd_build_site)

    cs = sub.add_parser(
        "check-site",
        help="check every link of a built site: local targets and fragments exist, nothing "
        "points at the network, every file reachable from index.html",
    )
    cs.add_argument(
        "site", nargs="?", default=site_mod.DEFAULT_OUTPUT, help="site directory (default: site)"
    )
    cs.set_defaults(func=_cmd_check_site)

    ri = sub.add_parser(
        "rhyme-index",
        help="every rhyme pair grouped by rhyme sound, with final -e evidence: JSON and HTML",
    )
    ri.add_argument(
        "paths", nargs="*", default=corpora, help="corpus files (default: every committed text)"
    )
    ri.add_argument("--output", "-o", default="corpus/rhyme", help="output directory")
    ri.add_argument("--lexicon", help="JSON file of extra lexicon entries")
    ri.set_defaults(func=_cmd_rhyme_index)

    mp = sub.add_parser(
        "metrical-profile",
        help="the same metrical measurements for every text, and how each differs: JSON and HTML",
    )
    mp.add_argument(
        "paths",
        nargs="*",
        default=corpora,
        help="corpus files, each with its .report.json beside it (default: every committed text)",
    )
    mp.add_argument("--output", "-o", default="corpus/metre", help="output directory")
    mp.add_argument(
        "--format",
        choices=["files", "text", "json"],
        default="files",
        help="files (default): write JSON and HTML to --output; text or json: print instead",
    )
    mp.add_argument("--lexicon", help="JSON file of extra lexicon entries (as the reports used)")
    mp.set_defaults(func=_cmd_metrical_profile)

    pr = sub.add_parser(
        "pronounce",
        help="a cited, rule-traced IPA line for every corpus line, with conflicts and coverage",
    )
    pr.add_argument(
        "paths", nargs="*", default=corpora, help="corpus files (default: every committed text)"
    )
    pr.add_argument("--output", "-o", default="corpus/ipa", help="output directory")
    pr.add_argument(
        "--format",
        choices=["files", "text", "json"],
        default="files",
        help="files (default): write TSVs, JSON and report.md to --output; text or json: print "
        "the report instead",
    )
    pr.add_argument(
        "--line", nargs="+", help="transcribe these lines instead, with each word's rules"
    )
    pr.add_argument("--feet", type=int, default=5, help="metre of --line (default 5)")
    pr.add_argument("--lexicon", help="JSON file of extra lexicon entries")
    pr.set_defaults(func=_cmd_pronounce)

    others = [f"corpus/{stem}.txt" for stem in reader_mod.OTHER_STEMS]
    cf = sub.add_parser(
        "compare-forms",
        help="the metrical profile by work and verse form: rhyme royal, Troilus and the short "
        "poems against the couplets",
    )
    cf.add_argument(
        "paths",
        nargs="*",
        default=corpora + others,
        help="corpus files, each with its .report.json beside it (default: the Tales, Troilus "
        "Book I and the short poems)",
    )
    cf.add_argument("--output", "-o", default="corpus/forms", help="output directory")
    cf.add_argument(
        "--format",
        choices=["files", "text", "json"],
        default="files",
        help="files (default): write JSON, HTML and report.md to --output; text or json: print",
    )
    cf.add_argument("--lexicon", help="JSON file of extra lexicon entries (as the reports used)")
    cf.set_defaults(func=_cmd_compare_forms)

    rw = sub.add_parser("rhymes", help="look up words: rhyme sound, pairs and final -e evidence")
    rw.add_argument("words", nargs="+")
    rw.add_argument(
        "--corpus", nargs="+", default=corpora, help="corpus files (default: every committed text)"
    )
    rw.add_argument("--lexicon", help="JSON file of extra lexicon entries")
    rw.add_argument("--format", choices=["text", "json"], default="text")
    rw.set_defaults(func=_cmd_rhymes)

    re_ = sub.add_parser(
        "rhyme-evidence",
        help="check the lexicon's final -e decisions against the rhymes, with line references",
    )
    re_.add_argument(
        "--corpus", nargs="+", default=corpora, help="corpus files (default: every committed text)"
    )
    re_.add_argument("--lexicon", help="JSON file of extra lexicon entries")
    re_.add_argument("--format", choices=["text", "json"], default="text")
    re_.set_defaults(func=_cmd_rhyme_evidence)

    rg = sub.add_parser(
        "regenerate",
        help="rebuild every committed generated artefact in dependency order "
        "(--check: list what differs, write nothing)",
    )
    rg.add_argument("--root", default=".", help="repository root (default: current directory)")
    rg.add_argument(
        "--check",
        action="store_true",
        help="exit 1 and list the files that differ from a fresh build, without writing",
    )
    rg.add_argument(
        "--list",
        action="store_true",
        help="print the table of artefacts, commands and tests (as in CLAUDE.md) and exit",
    )
    rg.set_defaults(func=_cmd_regenerate)

    sp = sub.add_parser(
        "speak", help="render one line to a WAV file (mechanical formant approximation)"
    )
    sp.add_argument("text")
    sp.add_argument("--output", "-o", required=True, help="WAV file to write")
    sp.add_argument("--lexicon", help="JSON file of extra lexicon entries")
    sp.set_defaults(func=_cmd_speak)
    return parser


def main(argv: list[str] | None = None) -> int:
    """Run the command line and return the process exit code.

    ``argv`` defaults to ``sys.argv``; the chosen subcommand's handler returns the code.
    """
    args = build_parser().parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
