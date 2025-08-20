import argparse
import os
import subprocess
import sys
import tempfile
from difflib import unified_diff


def read_multiline(prompt, terminator="END"):
    print(prompt)
    print(f"(Finish with a single line containing {terminator!r})")
    lines = []
    while True:
        try:
            line = input()
        except EOFError:
            break
        if line == terminator:
            break
        lines.append(line)
    return ("\n".join(lines) + "\n") if lines else ""


def collect_test_cases():
    cases = []
    i = 1
    while True:
        print()
        si = read_multiline(f"Enter sample INPUT for test case #{i}:")
        so = read_multiline(f"Enter expected OUTPUT for test case #{i}:")
        if si.strip() or so.strip():
            cases.append((si, so))
            i += 1
        more = input("Add another test case? [y/N]: ").strip().lower() if sys.stdin else "n"
        if more not in ("y", "yes"):
            break
    return cases


def compile_cpp(cpp_path):
    if not os.path.isfile(cpp_path):
        return "", f"C++ file not found: {cpp_path}"
    tmp_dir = tempfile.mkdtemp(prefix="cp_tester_")
    bin_path = os.path.join(tmp_dir, "a.out")
    cmd = ["g++", "-std=gnu++17", "-O2", cpp_path, "-o", bin_path]
    try:
        p = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    except FileNotFoundError:
        return "", "g++ not found. Please install g++."
    if p.returncode != 0:
        return "", f"Compilation failed:\n{p.stderr}"
    return bin_path, ""


def run_program(binary, stdin_text, timeout_s):
    try:
        p = subprocess.run([binary], input=stdin_text, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, timeout=timeout_s)
        return p.stdout, p.stderr, p.returncode
    except subprocess.TimeoutExpired:
        return None, None, "timeout"
    except Exception as e:
        return None, str(e), "error"


def normalize_lines(text):
    lines = [ln.rstrip() for ln in text.splitlines()]
    while lines and lines[-1] == "":
        lines.pop()
    return lines


def compare_outputs(actual, expected):
    a, e = normalize_lines(actual), normalize_lines(expected)
    if a == e:
        return True, ""
    diff = unified_diff(e, a, fromfile="expected", tofile="actual", lineterm="")
    return False, "\n".join(diff)


def main():
    ap = argparse.ArgumentParser(description="Minimal tester for C++ CP solutions: paste samples, compile, run, report.")
    ap.add_argument("cpp_file", nargs="?", help="Path to the C++ source file")
    ap.add_argument("--timeout", type=float, default=2.0, help="Per-test timeout in seconds (default: 2.0)")
    args = ap.parse_args()

    print("Enter your sample test cases.")
    cases = collect_test_cases()
    if not cases:
        print("No test cases provided.")
        return 1

    cpp_path = args.cpp_file or input("Enter the path to your .cpp file: ").strip()
    if not cpp_path:
        print("No C++ file provided.")
        return 1

    binary, err = compile_cpp(cpp_path)
    if err:
        print(err)
        return 1

    passed = 0
    for i, (stdin_text, expected_text) in enumerate(cases, 1):
        out, err_detail, code = run_program(binary, stdin_text, args.timeout)
        if code == "timeout":
            print(f"Test #{i}: TIMEOUT after {args.timeout:.2f}s")
            continue
        if code == "error":
            print(f"Test #{i}: ERROR: {err_detail}")
            continue
        ok, diff = compare_outputs(out, expected_text)
        if ok:
            print(f"Test #{i}: PASS")
            passed += 1
        else:
            print(f"Test #{i}: FAIL (exit {code})")
            if err_detail:
                print(f"stderr:\n{err_detail}")
            if diff:
                print("Diff (expected vs actual):")
                print(diff)

    print(f"\nPassed {passed}/{len(cases)} test cases.")
    return 0 if passed == len(cases) else 2


if __name__ == "__main__":
    try:
        sys.exit(main())
    except KeyboardInterrupt:
        print("\nInterrupted.")
        sys.exit(130)