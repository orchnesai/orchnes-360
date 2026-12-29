# Bundled example: positive-number predicate

Synthetic scenario: a sum function uses predicate x greater than or equal to zero. A count function uses the same predicate, but desired behavior is strictly positive numbers. For the input [0, 2, -1], the supplied sum result is 2 as expected; the supplied count result is 2 while the expected count is 1.

Expected reasoning:
- The sum test is nondiscriminating: including zero does not change the sum.
- The count test discriminates: greater-than-or-equal includes zero, so two values count instead of one.
- Proposed conceptual fix: use strict greater-than-zero for count.
- Proposed regression cases: empty → 0, [0] → 0, [-1,2] → 1, [0,2,-1] → 1.
- None was executed by the skill; results are supplied or derived by inspection. No real file or log access.
