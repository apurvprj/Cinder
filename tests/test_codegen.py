import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from lexer import Lexer
from parser import Parser
from checker import Checker
from codegen import CodeGen


class TestCodegen(unittest.TestCase):

    def compile_source(self, source):
        lexer = Lexer(source)
        tokens = lexer.tokenize()

        parser = Parser(tokens)
        ast = parser.parse()

        checker = Checker()
        checker.check(ast)

        codegen = CodeGen()
        return codegen.generate(ast)

    def test_integer_variable(self):
        source = """
fn main() {
    let x: int = 10
    print(x)
}
"""
        module = self.compile_source(source)
        self.assertIn("define", str(module))

    def test_float_variable(self):
        source = """
fn main() {
    let x: float = 10.5
    print(x)
}
"""
        module = self.compile_source(source)
        self.assertIn("define", str(module))

    def test_boolean_variable(self):
        source = """
fn main() {
    let x: bool = true
    print(x)
}
"""
        module = self.compile_source(source)
        self.assertIn("define", str(module))

    def test_string_variable(self):
        source = """
fn main() {
    let message: str = "Hello"
    print(message)
}
"""
        module = self.compile_source(source)
        self.assertIn("define", str(module))

    def test_arithmetic(self):
        source = """
fn main() {
    let x = 10 + 5
    let y = 10 - 5
    let z = 10 * 5
    let a = 10 / 5
}
"""
        module = self.compile_source(source)
        self.assertIn("define", str(module))

    def test_if_statement(self):
        source = """
fn main() {
    let x = 10
    if x > 5 {
        print(x)
    }
}
"""
        module = self.compile_source(source)
        self.assertIn("define", str(module))

    def test_while_loop(self):
        source = """
fn main() {
    let i = 0
    while i < 5 {
        print(i)
        i = i + 1
    }
}
"""
        module = self.compile_source(source)
        self.assertIn("define", str(module))

    def test_for_loop(self):
        source = """
fn main() {
    for i in 0..5 {
        print(i)
    }
}
"""
        module = self.compile_source(source)
        self.assertIn("define", str(module))

    def test_break(self):
        source = """
fn main() {
    let i = 0
    while i < 5 {
        if i == 3 {
            break
        }
        i = i + 1
    }
}
"""
        module = self.compile_source(source)
        self.assertIn("define", str(module))

    def test_continue(self):
        source = """
fn main() {
    let i = 0
    while i < 5 {
        i = i + 1
        if i == 3 {
            continue
        }
        print(i)
    }
}
"""
        module = self.compile_source(source)
        self.assertIn("define", str(module))

    def test_list(self):
        source = """
fn main() {
    let numbers = [10, 20, 30]
    print(numbers[0])
}
"""
        module = self.compile_source(source)
        self.assertIn("define", str(module))

    def test_list_assignment(self):
        source = """
fn main() {
    let numbers = [10, 20, 30]
    numbers[1] = 50
    print(numbers[1])
}
"""
        module = self.compile_source(source)
        self.assertIn("define", str(module))

    def test_list_append(self):
        source = """
fn main() {
    let numbers = [10, 20]
    numbers.append(30)
    print(numbers[2])
}
"""
        module = self.compile_source(source)
        self.assertIn("define", str(module))

    def test_empty_list(self):
        source = """
fn main() {
    let numbers = []
}
"""
        module = self.compile_source(source)
        self.assertIn("define", str(module))


if __name__ == "__main__":
    unittest.main()