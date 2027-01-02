# Changelog

All notable changes to Cinder are documented in this file.

## [0.2.0] - 2027-01-02

### Added
- Added range-based `for` loops.
- Added `break` and `continue` statements.
- Added dynamic list support.
- Added list indexing and element access.
- Added list element assignment.
- Added the `append()` operation for lists.
- Added string support.
- Added additional language examples.
- Added code generation tests for new features.

### Improved
- Improved LLVM code generation.
- Updated compatibility with `llvmlite 0.50`.
- Improved loop control flow.
- Improved dynamic list handling.
- Improved compiler functionality and reliability.

### Testing
- All 14 code generation tests pass.
- Added tests for variables and data types.
- Added tests for arithmetic and comparisons.
- Added tests for conditional statements and loops.
- Added tests for `break` and `continue`.
- Added tests for list creation, indexing, assignment, and append operations.
- Verified successful compilation and execution of the full integration example.

## [0.1.0] - Initial Release

### Added
- Initial Cinder compiler implementation.
- Static type checking.
- Automatic type inference.
- Mutable variables using `let`.
- Immutable variables using `im`.
- Integer, float, and Boolean data types.
- Conditional statements (`if` and `else`).
- `while` loops.
- Built-in `print()` function.
- LLVM-based code generation.
- Native Windows x64 executable compilation.
- LLVM optimization levels O0, O1, O2, and O3.

### Platform
- Windows 10
- Windows 11
- x64 architecture
