# 🔥 Cinder

### A statically typed, compiled programming language built with Python and LLVM.

Cinder is an experimental programming language focused on readable syntax, static type checking, and native executable compilation.

**Write simple code. Compile to native executables.**

[Download Cinder for Windows](https://github.com/apurvprj/Cinder/releases/latest) · [Report a Bug](https://github.com/apurvprj/Cinder/issues) · [Changelog](CHANGELOG.md)

## Features

- Static type checking
- Automatic type inference
- Mutable and immutable variables
- Integer, floating-point, and Boolean types
- `if` / `else` conditional statements
- `while` loops
- `main` function
- Built-in `print()` function
- LLVM intermediate representation and optimization
- Native Windows x64 executable compilation

## Installation

### Windows

Cinder currently targets Windows 10 and Windows 11 on x64 systems.

1. Visit the [Cinder Releases](https://github.com/YOUR_USERNAME/Cinder/releases/latest) page.
2. Download `Cinder-Setup.exe`.
3. Run the installer.
4. Open a new PowerShell or Command Prompt window.

Verify the installation:

```powershell
cinder --help
```

## Getting Started

Create a file named `hello.cin`:

```rust
fn main() {
    let x = 10
    let y = 20

    im sum: int = x + y

    print(sum)
}
```

Compile it:

```powershell
cinder hello.cin -o hello.exe
```

Run it:

```powershell
.\hello.exe
```

Expected output:

```text
30
```

## Language Basics

### Variables

`let` declares a mutable variable:

```rust
let number = 10
number = 20
```

`im` declares an immutable variable:

```rust
im number = 100
```

Immutable variables cannot be reassigned.

### Data Types

| Type | Description |
|---|---|
| `int` | Integer numbers |
| `float` | Floating-point numbers |
| `bool` | Boolean values |

Example:

```rust
let age: int = 18
let price: float = 19.99
let active: bool = true
```

Cinder can infer types when an annotation is omitted:

```rust
let count = 10
let temperature = 25.5
let enabled = true
```

### Conditional Statements

```rust
fn main() {
    let number = 10

    if number > 5 {
        print(1)
    } else {
        print(0)
    }
}
```

### While Loops

```rust
fn main() {
    let count = 0

    while count < 5 {
        print(count)
        count = count + 1
    }
}
```

### Comments

Use `//` for single-line comments:

```rust
// This is a comment
let number = 10
```

## Compiler Usage

Compile a source file:

```powershell
cinder main.cin
```

Choose an output filename:

```powershell
cinder main.cin -o program.exe
```

Choose an optimization level:

```powershell
cinder main.cin -O 2
```

| Option | Description |
|---|---|
| `-O 0` | No optimization |
| `-O 1` | Basic optimization |
| `-O 2` | Higher optimization |
| `-O 3` | Maximum optimization |

## Compiler Pipeline

```text
Cinder Source (.cin)
        |
        v
      Lexer
        |
        v
      Parser
        |
        v
 Abstract Syntax Tree
        |
        v
 Semantic Type Checker
        |
        v
 LLVM Code Generator
        |
        v
  LLVM Optimizer
        |
        v
 Native Object File
        |
        v
      Linker
        |
        v
 Windows Executable (.exe)
```

## Technology Stack

| Technology | Purpose |
|---|---|
| Python | Compiler implementation |
| llvmlite | LLVM integration |
| LLVM | Code generation and optimization |
| PyInstaller | Standalone compiler packaging |
| Inno Setup | Windows installer creation |

## Project Structure

```text
Cinder/
├── cinder.py
├── lexer.py
├── parser.py
├── tokens.py
├── ast_nodes.py
├── checker.py
├── codegen.py
├── shell.py
├── examples/
├── benchmarks/
├── tests/
├── build_scripts/
├── toolchain/
├── README.md
├── CHANGELOG.md
├── LICENSE
└── .gitignore
```

## Development Status

Cinder is in early development.

| Component | Status |
|---|---|
| Lexer | Complete |
| Parser | Complete |
| Abstract Syntax Tree | Complete |
| Semantic checker | Implemented |
| LLVM code generator | Implemented |
| Native compilation | Working |
| Windows packaging | Implemented |
| Linux support | Not yet verified |
| macOS support | Not yet verified |

## Roadmap

Potential future improvements:

- Function parameters and return types
- Strings and arrays
- More built-in functions
- Modules and imports
- Improved compiler diagnostics
- Further optimization work
- Linux and macOS support
- Package manager

## Contributing

Bug reports, suggestions, and pull requests are welcome.

1. Fork this repository.
2. Create a branch for your change.
3. Make and test your changes.
4. Open a pull request describing the change.

## License

A license has not yet been selected. Until a license is added to the repository, do not assume that the source code may be reused or redistributed.

---

**Cinder Programming Language**

*Write simply. Compile natively.*

