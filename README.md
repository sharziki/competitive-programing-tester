# Competitive Programming cli Stress Tester

## Quick Start

1. Install dependencies:
   pip install -r requirements.txt

2. Test your solution:
   python3 cp_tester.py your_solution.cpp

3. Or test the included sample:
   python3 cp_tester.py sample_solution.cpp

## How to Use

1. Run the tester with your C++ file
2. Enter test cases when prompted:
   - Input the sample input (finish with END)
   - Input the expected output (finish with END)
   - Repeat for more test cases
3. The tester compiles your code and runs each test case
4. View results: PASS/FAIL status and diffs for failed tests

## Sample Solution

The included sample_solution.cpp reads N integers and outputs their sum.

Example test case:
Input: 
5
1 2 3 4 5
Expected output: 15

## Requirements

- Python 3.6+
- g++ compiler
- Rich library (this is autoinstalled via requirements.txt)
