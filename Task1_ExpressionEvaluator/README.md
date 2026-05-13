# Scientific Expression Evaluator

Open index.html in any browser. No installs needed.

## What it does
Takes a math expression and shows the result.
Supports: +, -, *, /, ^, (), sin, cos, tan, log, sqrt, pi, e

## How I built it
Plain HTML, CSS and JavaScript — no libraries or frameworks.

I avoided using eval() directly because it's unsafe.
Instead I used the Function constructor and only passed
in the math functions I needed (sin, cos, tan, log, sqrt).

Constants pi and e are replaced with their actual values
before evaluation. Results are rounded to avoid floating
point noise like 0.0000000001.

## Error handling
If the expression is wrong, a red error message shows up.
The app never crashes.

## Examples to try
- sin(pi/2) → 1
- sqrt(144) → 12
- 2^10 → 1024
- log(1000) → 3
- (3+4) * 2 → 14