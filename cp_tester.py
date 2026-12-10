import argparse, os, subprocess, sys, tempfile
from difflib import unified_diff
from typing import List, Tuple, Optional
from rich.console import Console
from rich.progress import Progress, SpinnerColumn, TextColumn
from rich.table import Table
from rich.syntax import Syntax

# USED DOCUMENTATION


console = Console()

def read_multiline(prompt: str, terminator: str = "END") -> str:
    console.print(f"{prompt}\n(Finish with {terminator})")
    lines = []
    while True:
        try:
            line = input()
            if line == terminator: break
            lines.append(line)
        except EOFError: break
    return ("\n".join(lines) + "\n") if lines else ""

def collect_test_cases() -> List[Tuple[str, str]]:
    cases, i = [], 1
    while True:
        si = read_multiline(f"Input #{i}:")
        so = read_multiline(f"Expected #{i}:")
        if si.strip() or so.strip():
            cases.append((si, so))
            i += 1
        if input("More? [y/N]: ").strip().lower() not in ("y", "yes"): break
    return cases

def compile_cpp(cpp_path: str) -> Tuple[str, str]:
    if not os.path.isfile(cpp_path):
        return "", f"C++ file not found: {cpp_path}"
    with Progress(SpinnerColumn(), TextColumn("[progress.description]{task.description}"), console=console) as progress:
        task = progress.add_task("Compiling...", total=None)
        tmp_dir = tempfile.mkdtemp(prefix="cp_tester_")
        bin_path = os.path.join(tmp_dir, "a.out")
        try:
            p = subprocess.run(["g++", "-std=gnu++17", "-O2", cpp_path, "-o", bin_path], 
                              stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
            return (bin_path, "") if p.returncode == 0 else ("", f"Compilation failed:\n{p.stderr}")
        except FileNotFoundError:
            return "", "g++ not found. Please install g++."

def run_program(binary: str, stdin_text: str, timeout_s: float) -> Tuple[Optional[str], Optional[str], str]:
    try:
        p = subprocess.run([binary], input=stdin_text, stdout=subprocess.PIPE, stderr=subprocess.PIPE, 
                          text=True, timeout=timeout_s)
        return p.stdout, p.stderr, p.returncode
    except subprocess.TimeoutExpired: return None, None, "timeout"
    except Exception as e: return None, str(e), "error"

def compare_outputs(actual: str, expected: str) -> Tuple[bool, str]:
    a = [ln.rstrip() for ln in actual.splitlines()]
    e = [ln.rstrip() for ln in expected.splitlines()]
    while a and a[-1] == "": a.pop()
    while e and e[-1] == "": e.pop()
    if a == e: return True, ""
    diff = unified_diff(e, a, fromfile="expected", tofile="actual", lineterm="")
    return False, "\n".join(diff)

def main() -> int:
    ap = argparse.ArgumentParser(description="Test C++ solutions")
    ap.add_argument("cpp_file", nargs="?", help="Path to C++ file")
    ap.add_argument("--timeout", type=float, default=2.0, help="Timeout in seconds")
    args = ap.parse_args()
    
    cases = collect_test_cases()
    if not cases: return 1
    
    cpp_path = args.cpp_file or input("C++ file: ").strip()
    if not cpp_path: return 1
    
    binary, err = compile_cpp(cpp_path)
    if err: console.print(f"[red]{err}[/red]"); return 1
    
    results = []
    with Progress(SpinnerColumn(), TextColumn("[progress.description]{task.description}"), console=console) as progress:
        task = progress.add_task("Testing...", total=len(cases))
        for i, (stdin_text, expected_text) in enumerate(cases, 1):
            progress.update(task, description=f"Test #{i}")
            out, err_detail, code = run_program(binary, stdin_text, args.timeout)
            if code == "timeout": results.append({"status": "TIMEOUT"})
            elif code == "error": results.append({"status": "ERROR"})
            else:
                ok, diff = compare_outputs(out, expected_text)
                results.append({"status": "PASS" if ok else "FAIL", "diff": diff if not ok else ""})
            progress.advance(task)
    
    table = Table(box=None, show_header=False)
    table.add_column("", style="cyan"); table.add_column("", style="white")
    passed = sum(1 for r in results if r["status"] == "PASS")
    for i, result in enumerate(results, 1):
        status = {"PASS": "[green]PASS[/green]", "FAIL": "[red]FAIL[/red]", 
                 "TIMEOUT": "[yellow]TIMEOUT[/yellow]", "ERROR": "[red]ERROR[/red]"}[result["status"]]
        table.add_row(f"#{i}", status)
    console.print(); console.print(table); console.print(f"{passed}/{len(cases)} passed")
    
    failed_tests = [(i, r) for i, r in enumerate(results, 1) if r["status"] == "FAIL"]
    if failed_tests:
        console.print()
        for test_num, result in failed_tests:
            if result.get("diff"):
                console.print(f"[red]Test #{test_num}:[/red]")
                console.print(Syntax(result["diff"], "diff"))
    
    return 0 if passed == len(cases) else 2

if __name__ == "__main__":
    try: sys.exit(main())
    except KeyboardInterrupt: console.print("\nInterrupted."); sys.exit(130)
    except Exception as e: console.print(f"[red]Error:[/red] {e}"); sys.exit(1)