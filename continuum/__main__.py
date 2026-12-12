"""Offline command line for frozen numerical campaigns and their evidence."""
from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
import sqlite3
import sys
import tempfile
import uuid

from . import __version__
from .study import DEFAULT_STUDY, OBJECTIVES, POLICIES, Study, builtin_study, load_study


def write_new_text(path: str | Path, text: str) -> None:
    destination = Path(path)
    destination.parent.mkdir(parents=True, exist_ok=True)
    staging = destination.with_name(f".{destination.name}.{uuid.uuid4().hex}.staging")
    try:
        with staging.open("x", encoding="utf-8") as handle:
            handle.write(text)
            handle.flush()
            os.fsync(handle.fileno())
        # A hard link publishes a complete regular file and refuses a racing destination.
        os.link(staging, destination)
        parent_fd = os.open(destination.parent, os.O_RDONLY | os.O_DIRECTORY)
        try:
            os.fsync(parent_fd)
        finally:
            os.close(parent_fd)
    finally:
        staging.unlink(missing_ok=True)


def write_new_json(path: str | Path, value: object) -> None:
    write_new_text(path, json.dumps(value, indent=2, sort_keys=True, allow_nan=False) + "\n")


def emit(value: object) -> None:
    print(json.dumps(value, indent=2, sort_keys=True, allow_nan=False))


def parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="python3 -m continuum", description=__doc__)
    p.add_argument("--version", action="version", version=f"Research Continuum {__version__}")
    commands = p.add_subparsers(dest="command", required=True)
    study = commands.add_parser("study", help="Inspect the default protocol, or create an editable study draft")
    study.add_argument("--out", help="New JSON draft path; never replaces an existing file")
    study.add_argument("--objective", choices=OBJECTIVES, help="Create a schema-2 built-in study")
    study.add_argument("--baseline", choices=POLICIES)
    study.add_argument("--candidate", choices=POLICIES)
    init = commands.add_parser("init", help="Validate and freeze a study in a new campaign database")
    init.add_argument("--study", required=True)
    init.add_argument("--db", required=True)
    for name in ("run", "resume"):
        run = commands.add_parser(name, help="Reconcile interruptions and execute remaining finite trials")
        run.add_argument("--db", required=True)
        run.add_argument("--pause-after", type=int, metavar="N", help="Pause after N remaining logical trials")
    inspect = commands.add_parser("inspect", help="Inspect every trial/attempt and its retained cost")
    inspect.add_argument("--db", required=True)
    inspect.add_argument("--json", action="store_true", help="Return the full snapshot, including every observation/event")
    evaluate = commands.add_parser("evaluate", help="Validate and derive the bounded comparison from retained evidence")
    evaluate.add_argument("--db", required=True)
    export = commands.add_parser("export", help="Atomically export a terminal campaign into a new evidence directory")
    export.add_argument("--db", required=True)
    export.add_argument("--out", required=True)
    verify = commands.add_parser("verify", help="Check bundle inventory, raw policy replay and derived claims")
    verify.add_argument("--bundle", required=True)
    batch = commands.add_parser("verify-all", help="Verify each immediate study or campaign bundle")
    batch.add_argument("--dir", required=True, help="Directory of exported bundles")
    reproduce = commands.add_parser("reproduce", help="Execute a verified bundle's study in a fresh database")
    reproduce.add_argument("--bundle", required=True)
    reproduce.add_argument("--db", required=True, help="New database, or an interrupted reproduction of this study")
    reproduce.add_argument("--record", required=True, help="New reproduction record JSON path")
    draft = commands.add_parser("campaign", help="Inspect or create an editable multi-study campaign draft")
    draft.add_argument("--out")
    for name in ("campaign-init", "campaign-run", "campaign-resume", "campaign-inspect", "campaign-export"):
        sub = commands.add_parser(name, help="Manage a frozen finite multi-study campaign")
        sub.add_argument("--dir", required=name != "campaign-init", help="Local campaign directory")
        if name == "campaign-init":
            sub.add_argument("--plan", required=True)
            sub.add_argument("--dry-run", action="store_true",
                             help="Validate the plan and print costs and seeds without writing a campaign")
        if name in ("campaign-run", "campaign-resume"):
            sub.add_argument("--pause-after", type=int, metavar="N")
        if name == "campaign-inspect":
            sub.add_argument("--json", action="store_true", help="Include all raw member evidence")
        if name == "campaign-export":
            sub.add_argument("--out", required=True)
    check = commands.add_parser("campaign-verify", help="Verify complete portable campaign evidence")
    check.add_argument("--bundle", required=True)
    replay = commands.add_parser("campaign-reproduce", help="Fresh source-bound execution of a complete campaign bundle")
    replay.add_argument("--bundle", required=True)
    replay.add_argument("--dir", required=True)
    replay.add_argument("--record", required=True)
    diff = commands.add_parser("campaign-diff", help="Verify and deterministically compare two portable campaign bundles")
    diff.add_argument("--base", required=True, help="Base verified campaign bundle directory")
    diff.add_argument("--target", required=True, help="Target verified campaign bundle directory")
    diff.add_argument("--format", choices=("json", "markdown"), default="json")
    diff.add_argument("--out", help="New output file path; never overwrites an existing file")
    return p


def verify_directory(root: Path) -> int:
    """Keep each verdict on one line, even with untrusted names or error text."""
    from . import campaign
    from .evidence import verify_bundle

    if root.is_symlink() or not root.is_dir():
        raise ValueError("expected a real directory of bundles")
    count = failures = 0
    for path in sorted(root.iterdir()):
        name = json.dumps(path.name)
        try:
            if path.is_symlink():
                raise ValueError("symbolic link refused")
            if path.is_file():
                continue
            if (path / "campaign.json").exists() or (path / "studies").exists():
                campaign.verify(path)
            else:
                verify_bundle(path)
        except Exception as exc:  # Isolate verifier failures to this entry and keep a failing exit.
            failures += 1
            print(f"FAIL {name} {type(exc).__name__} {json.dumps(str(exc))}")
        else:
            print(f"PASS {name}")
        count += 1
    if not count:
        raise ValueError("no bundle directories found")
    return 2 if failures else 0


SUPPORTED_PLATFORMS = ("linux", "darwin")


def main(argv: list[str] | None = None) -> int:
    args = parser().parse_args(argv)
    if sys.platform not in SUPPORTED_PLATFORMS or sys.version_info < (3, 12):
        print("ERROR: This release requires Linux or macOS and Python 3.12 or newer; see verified environment limits.", file=sys.stderr)
        return 2
    from . import store
    from .evidence import canonical_bytes, compare_reproduction, export_bundle, summarize, verify_bundle
    try:
        if args.command == "campaign" or args.command.startswith("campaign-"):
            from . import campaign
            if args.command == "campaign":
                draft = campaign.default_plan()
                if args.out:
                    write_new_json(args.out, draft)
                    print("Created campaign draft. Inspect every study and the aggregate reserve before campaign-init.")
                else:
                    emit(draft)
            elif args.command == "campaign-init":
                if args.dry_run:
                    emit(campaign.preview(campaign.read_json(args.plan)))
                elif not args.dir:
                    raise ValueError("campaign-init requires --dir unless using --dry-run")
                else:
                    emit(campaign.summarize_campaign(campaign.create(campaign.read_json(args.plan), args.dir)))
            elif args.command in ("campaign-run", "campaign-resume"):
                emit(campaign.summarize_campaign(campaign.run(args.dir, max_trials=args.pause_after)))
            elif args.command == "campaign-inspect":
                current = campaign.inspect(args.dir)
                emit(current if args.json else campaign.summarize_campaign(current))
            elif args.command == "campaign-export":
                print("Exported verified campaign:", campaign.export(campaign.inspect(args.dir), args.out))
            elif args.command == "campaign-verify":
                current = campaign.verify(args.bundle)
                emit({"verified": True, "summary": campaign.summarize_campaign(current)})
            elif args.command == "campaign-reproduce":
                bundle, directory, record = (Path(p).resolve() for p in (args.bundle, args.dir, args.record))
                if (any(p == bundle or bundle in p.parents for p in (directory, record))
                        or directory == record or directory in record.parents or record in directory.parents
                        or directory in bundle.parents):
                    raise ValueError("Reproduction bundle, campaign and record paths must be separate")
                if os.path.lexists(args.record):
                    raise ValueError("Reproduction record already exists")
                record.parent.mkdir(parents=True, exist_ok=True)
                with tempfile.TemporaryFile(dir=record.parent):
                    pass
                already_terminal = (directory.exists()
                                    and campaign.summarize_campaign(campaign.inspect(args.dir))["complete"])
                proof = campaign.reproduce(args.bundle, args.dir)
                proof["publication_context"] = ("reconciled record for a completed source-bound campaign reproduction; no new execution claimed"
                                                if already_terminal else "record from this new or resumed source-bound campaign execution")
                write_new_json(args.record, proof)
                emit(proof)
                return 0 if proof["status"] == "MATCH" else 1
            elif args.command == "campaign-diff":
                from . import diff
                out_path: Path | None = None
                if args.out:
                    # Check the literal path first: resolving a dangling symlink would otherwise
                    # hide the existing link and create its target.
                    if os.path.lexists(args.out):
                        raise ValueError("Diff output path already exists; choose a new path")
                    out_path = Path(args.out).resolve()
                    base_path, target_path = Path(args.base).resolve(), Path(args.target).resolve()
                    candidates = (out_path, *out_path.parents)
                    for protected in (base_path, target_path):
                        if any(p == protected or (p.exists() and protected.exists() and os.path.samefile(p, protected))
                               for p in candidates):
                            raise ValueError("Diff output must stay outside the accepted input bundles")
                    if os.path.lexists(out_path):
                        raise ValueError("Diff output path already exists; choose a new path")
                record = diff.diff_campaigns(args.base, args.target)
                if args.format == "markdown":
                    rendered = diff.render_markdown(record)
                    if out_path is not None:
                        write_new_text(out_path, rendered)
                    print(rendered, end="")
                else:
                    if out_path is not None:
                        write_new_json(out_path, record)
                    emit(record)
        elif args.command == "study":
            study = (builtin_study(args.objective or OBJECTIVES[0], args.baseline or "uniform_random",
                                   args.candidate or "coordinate_refinement")
                     if any((args.objective, args.baseline, args.candidate)) else Study.from_dict(DEFAULT_STUDY))
            if args.out:
                write_new_json(args.out, study.to_dict())
                print("Created study draft. Inspect bounded fields before init freezes a campaign.")
            else:
                emit(study.to_dict())
        elif args.command == "init":
            snapshot = store.create(load_study(args.study), args.db)
            emit({"campaign_id": snapshot["campaign_id"], "study_digest": snapshot["study_digest"],
                  "reserved_evaluations": sum(a["capacity"] for a in snapshot["allocations"]),
                  "trial_count": len(snapshot["trial_specs"]), "status": "FROZEN"})
        elif args.command in ("run", "resume"):
            snapshot = store.run(args.db, max_trials=args.pause_after)
            emit(summarize(snapshot))
        elif args.command == "inspect":
            snapshot = store.inspect(args.db)
            if args.json:
                emit(snapshot)
            else:
                print("Campaign:", snapshot["campaign_id"])
                print("Question:", snapshot["study"]["question"])
                print("Trial | attempt | status | charged evaluations | recorded evaluations | best (partial if not completed)")
                attempted = set()
                for attempt in snapshot["attempts"]:
                    attempted.add(attempt["trial_id"])
                    terminal = attempt["terminal"]
                    status = terminal["status"] if terminal else "STARTED"
                    best = terminal["best"] if terminal else None
                    print(f"{attempt['trial_id']} | {attempt['number']} | {status} | {attempt['charged_evaluations']} | "
                          f"{len(attempt['observations'])} | {best}")
                    if terminal and status != "COMPLETED":
                        print("  Reason:", terminal["reason"])
                for trial in snapshot["trial_specs"]:
                    if trial["id"] not in attempted:
                        print(f"{trial['id']} | — | NOT STARTED | 0 | 0 | —")
                print("Use --json for every point/value, source link and event.")
        elif args.command == "evaluate":
            emit(summarize(store.inspect(args.db)))
        elif args.command == "export":
            destination = export_bundle(store.inspect(args.db), Path(args.out))
            print("Exported verified evidence bundle:", destination)
        elif args.command == "verify-all":
            return verify_directory(Path(args.dir))
        elif args.command == "verify":
            snapshot = verify_bundle(Path(args.bundle))
            emit({"verified": True, "campaign_id": snapshot["campaign_id"], "summary": summarize(snapshot)})
        elif args.command == "reproduce":
            original = verify_bundle(Path(args.bundle))
            record_path, database_path, bundle_path = (Path(p).resolve() for p in (args.record, args.db, args.bundle))
            if record_path == database_path:
                raise ValueError("Reproduction record and database must have different paths")
            if any(p == bundle_path or bundle_path in p.parents for p in (record_path, database_path)):
                raise ValueError("Reproduction outputs must stay outside the accepted input bundle")
            if os.path.lexists(args.record):
                raise ValueError("Reproduction record already exists; choose a new record path")
            record_path.parent.mkdir(parents=True, exist_ok=True)
            # Fail before admitting work when the output parent cannot accept a record.
            with tempfile.TemporaryFile(dir=record_path.parent):
                pass
            resumed_terminal = False
            source_digest = hashlib.sha256(canonical_bytes(original)).hexdigest()
            source_id = "source-reproduction-" + original["campaign_id"]
            if Path(args.db).exists():
                fresh = store.inspect(args.db)
                resumed_terminal = summarize(fresh)["campaign_complete"]
                bindings = [r for r in fresh["source_records"] if r["id"] == source_id]
                if len(bindings) != 1 or bindings[0]["locator"] != "sha256:" + source_digest:
                    raise ValueError("Existing database was not created for reproducing this exact bundle")
                if fresh["campaign_id"] == original["campaign_id"]:
                    raise ValueError("Reproduction requires a fresh campaign, not the producer database")
                if (fresh["study_digest"], fresh["evaluator_digest"]) != (original["study_digest"], original["evaluator_digest"]):
                    raise ValueError("Existing reproduction database does not match this bundle")
            else:
                store.create(Study.from_dict(original["study"]), args.db,
                             expected_evaluator=original["evaluator_digest"],
                             reproduction_source={"campaign_id": original["campaign_id"], "evidence_digest": source_digest})
            fresh = store.run(args.db)
            record = compare_reproduction(original, fresh)
            record["publication_context"] = ("reconciled record for a completed, source-bound reproduction; no new execution claimed"
                                             if resumed_terminal else "record from this new or resumed source-bound execution")
            record["execution_created_at"] = fresh["created_at"]
            write_new_json(args.record, record)
            emit(record)
            return 0 if record["status"] == "MATCH" else 1
        return 0
    except KeyboardInterrupt:
        print("Interrupted. The campaign and charged costs are retained; use resume with the same database.", file=sys.stderr)
        return 130
    except (ValueError, RuntimeError, OSError, sqlite3.Error) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
