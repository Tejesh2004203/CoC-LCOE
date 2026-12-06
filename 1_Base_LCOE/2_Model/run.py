"""Run the LCOE model: load -> assemble -> LCOE -> checks -> write, once per Hatton WACC case.

    python 2_Model/run.py                    # uses LCOE_Input_Data.xlsx (in 1_Data_Inputs/)
    python 2_Model/run.py path/to/book.xlsx

CENTRAL results go to 3_Data_Outputs/ (the headline numbers); LOW and HIGH go to 3_Data_Outputs/wacc_low/ and
3_Data_Outputs/wacc_high/ with the same files. Only the WACC tab differs between the three runs.

The book must be saved after calculating (Excel: open, let it calculate, save), because
Python reads stored cell values, not formulas.
"""
import sys
from pathlib import Path

import checks
import write_outputs as out
from assemble import assemble
from config import CENTRAL, DATA_BOOK, OUTPUT_DIR, WACC_CASES
from lcoe import lcoe
from load_inputs import load
from settings import load_constants


def case_dir(wacc_case):
    """Where a WACC case's results live."""
    return OUTPUT_DIR if wacc_case == CENTRAL else OUTPUT_DIR / f"wacc_{wacc_case.lower()}"


def run_case(book_path, wacc_case):
    book, tables, book_sha256 = load(book_path, wacc_case)
    const = load_constants(book)
    cases, not_applicable = assemble(tables, const)
    result = lcoe(cases, const)

    example_check, example_table = checks.worked_example(book, cases, result, wacc_case)
    book.close()
    results = [
        checks.complete(cases),
        checks.counts(cases, not_applicable, tables["countries"]["Code"].nunique()),
        checks.definitions(cases),
        checks.closed_form(cases, result, const),
        example_check,
    ]
    passed = all(ok for _, ok, _ in results)

    folder = case_dir(wacc_case)
    folder.mkdir(parents=True, exist_ok=True)
    log = folder / "run_log.md"
    files = []
    if passed:
        table = out.results_table(cases, result)
        files = [folder / "lcoe_results.csv", folder / "lcoe_results.xlsx"]
        table.to_csv(files[0], index=False)
        out.write_excel(table, const.base_year, files[1])
        if example_table is not None:
            files.append(folder / "example_check.csv")
            example_table.to_csv(files[-1], index=False)
    out.write_log(log, book_path, book_sha256, const, results, len(cases), files + [log], wacc_case)

    print(f"\nWACC {wacc_case}")
    for name, ok, detail in results:
        print(f"{'PASS' if ok else 'FAIL'}  {name}: {detail}")
    if not passed:
        sys.exit(f"A check failed: no results written for WACC {wacc_case}. See {log}")
    print(f"Wrote {len(cases)} LCOEs to {folder}")


def main(book_path=DATA_BOOK):
    for wacc_case in WACC_CASES:
        run_case(Path(book_path).resolve(), wacc_case)


if __name__ == "__main__":
    main(*sys.argv[1:2])
