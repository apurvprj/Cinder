
import sys
from pathlib import Path

from llvmlite import binding

from lexer import Lexer
from parser import Parser
from checker import Checker
from codegen import CodeGen


def main():
    file_path = Path("test.cin")

    if not file_path.is_file():
        print("Error: test.cin not found")
        sys.exit(1)

    try:
        # Read source
        source = file_path.read_text(encoding="utf-8")

        # Lexer
        lexer = Lexer(source)
        tokens = lexer.tokenize()
        print("[1/5] Lexer passed")

        # Parser
        parser = Parser(tokens)
        program = parser.parse()
        print("[2/5] Parser passed")

        # Semantic checker
        checker = Checker()
        checker.check(program)
        print("[3/5] Semantic checker passed")

        # LLVM code generation
        codegen = CodeGen()
        llvm_ir = codegen.generate(program)
        print("[4/5] LLVM IR generated")

        # LLVM verification
        module = binding.parse_assembly(llvm_ir)
        module.verify()
        print("[5/5] LLVM verification passed")

        # Save LLVM IR
        Path("output.ll").write_text(
            llvm_ir,
            encoding="utf-8"
        )

        print("\nLLVM IR saved to output.ll")

        print("\nGenerated LLVM IR:")
        print(llvm_ir)

    except Exception as error:
        print(f"\nCinder Error: {error}")
        sys.exit(1)


if __name__ == "__main__":
    main()
