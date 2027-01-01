
import os
import sys
import subprocess
import tempfile
from pathlib import Path


VERSION = "0.2.0"

ROOT = Path(__file__).resolve().parent
COMPILER = ROOT / "cinder.py"


class CinderShell:
    def __init__(self):
        self.optimization = 1
        self.show_tokens = False
        self.last_ir = None

    def banner(self):
        print(f"""
Cinder {VERSION}
Interactive Runner

Optimization: O{self.optimization}

Commands:
  :help          Show commands
  :tokens        Toggle token output
  :opt <level>   Set optimization level (0-3)
  :ir            Show last generated LLVM IR
  :clear         Clear terminal
  :exit          Exit shell

Enter a Cinder program. It will compile and run automatically.
""")

    def help(self):
        print("""
Cinder Shell Commands

  :help          Show this help
  :tokens        Toggle token output
  :opt 0         Disable LLVM optimization
  :opt 1         Enable O1 optimization
  :opt 2         Enable O2 optimization
  :opt 3         Enable O3 optimization
  :ir            Display the last LLVM IR
  :clear         Clear terminal
  :exit          Exit shell

Example:

fn main() {
    let x = 10
    let y = 20
    print(x + y)
}
""")

    def tokenize(self, source):
        try:
            from lexer import Lexer

            lexer = Lexer(source)
            return lexer.tokenize()

        except Exception as error:
            print(f"\nLexer error: {error}")
            return None

    def compile_and_run(self, source):
        if self.show_tokens:
            tokens = self.tokenize(source)

            if tokens is None:
                return

            print("\n[Tokens]")
            for token in tokens:
                print(token)

        with tempfile.TemporaryDirectory(prefix="cinder_") as temp:
            temp_dir = Path(temp)

            source_file = temp_dir / "program.cin"
            executable = temp_dir / "program.exe"

            source_file.write_text(source, encoding="utf-8")

            command = [
                sys.executable,
                str(COMPILER),
                str(source_file),
                "-o",
                str(executable),
                "-O",
                str(self.optimization),
            ]

            print("\n[Compiling]")

            try:
                result = subprocess.run(
                    command,
                    capture_output=True,
                    text=True,
                    cwd=str(ROOT),
                    timeout=60,
                )

                if result.stdout:
                    print(result.stdout, end="")

                if result.returncode != 0:
                    if result.stderr:
                        print(result.stderr, file=sys.stderr)

                    print("Compilation failed.")
                    return

                if result.stderr:
                    print(result.stderr, file=sys.stderr)

                ir_file = executable.with_suffix(".ll")

                if ir_file.exists():
                    self.last_ir = ir_file.read_text(encoding="utf-8")

                if not executable.exists():
                    print("Error: Compiler did not produce an executable.")
                    return

                print("\n[Running]")
                print("-" * 40)

                run_result = subprocess.run(
                    [str(executable)],
                    cwd=str(temp_dir),
                    timeout=30,
                )

                print("-" * 40)

                if run_result.returncode != 0:
                    print(
                        f"Program exited with code "
                        f"{run_result.returncode}"
                    )
                else:
                    print("Program finished successfully.")

            except subprocess.TimeoutExpired:
                print("Error: Operation timed out.")

            except KeyboardInterrupt:
                print("\nExecution interrupted.")

            except OSError as error:
                print(f"System error: {error}")

    def handle_command(self, command):
        parts = command.strip().split()

        if not parts:
            return True

        name = parts[0].lower()

        if name in (":exit", ":quit"):
            print("Goodbye!")
            return False

        elif name == ":help":
            self.help()

        elif name == ":tokens":
            self.show_tokens = not self.show_tokens
            status = "ON" if self.show_tokens else "OFF"
            print(f"Token output: {status}")

        elif name == ":opt":
            if len(parts) != 2:
                print("Usage: :opt <0-3>")
                return True

            try:
                level = int(parts[1])

                if level not in range(4):
                    raise ValueError

                self.optimization = level
                print(f"Optimization level set to O{level}")

            except ValueError:
                print("Invalid optimization level. Use 0, 1, 2, or 3.")

        elif name == ":ir":
            if self.last_ir is None:
                print("No LLVM IR available. Compile a program first.")
            else:
                print("\n[LLVM IR]")
                print(self.last_ir)

        elif name == ":clear":
            os.system("cls" if os.name == "nt" else "clear")

        else:
            print(f"Unknown command: {name}")
            print("Type :help for available commands.")

        return True

    def run(self):
        if not COMPILER.exists():
            print(f"Error: Compiler not found: {COMPILER}")
            return

        self.banner()

        while True:
            lines = []
            brace_count = 0

            try:
                first_line = input("cinder> ")

                if not first_line.strip():
                    continue

                if first_line.strip().startswith(":"):
                    if not self.handle_command(first_line):
                        break
                    continue

                lines.append(first_line)
                brace_count += self.count_braces(first_line)

                while brace_count > 0:
                    line = input("   ... ")

                    lines.append(line)
                    brace_count += self.count_braces(line)

                source = "\n".join(lines)
                self.compile_and_run(source)

            except KeyboardInterrupt:
                print("\nInput cancelled.")

            except EOFError:
                print("\nGoodbye!")
                break

    @staticmethod
    def count_braces(line):
        # Ignore braces inside line comments.
        line = line.split("//", 1)[0]
        return line.count("{") - line.count("}")


def start_shell():
    shell = CinderShell()
    shell.run()


if __name__ == "__main__":
    start_shell()
