
import argparse
import shutil
import subprocess
import sys
from pathlib import Path

from llvmlite import binding

from lexer import Lexer
from parser import Parser
from checker import Checker
from codegen import CodeGen


def get_app_directory():
    if getattr(sys, "frozen", False):
        return Path(sys._MEIPASS)

    return Path(__file__).resolve().parent


def find_latest_version(directory):
    directory = Path(directory)

    if not directory.is_dir():
        raise RuntimeError(f"Directory not found: {directory}")

    versions = [
        path for path in directory.iterdir()
        if path.is_dir()
    ]

    if not versions:
        raise RuntimeError(f"No versions found in {directory}")

    def version_key(path):
        try:
            return tuple(int(part) for part in path.name.split("."))
        except ValueError:
            return (0,)

    return sorted(versions, key=version_key)[-1]


def find_toolchain():
    """
    Prefer the bundled toolchain.
    Use the installed development toolchain only when running
    Cinder from Python and the bundled toolchain is unavailable.
    """

    app_dir = get_app_directory()

    # Bundled toolchain paths
    bundled_root = app_dir / "toolchain"

    bundled_lld = (
        bundled_root / "linker" / "lld-link.exe"
    )

    bundled_msvc = (
        bundled_root / "libraries" / "msvc"
    )

    bundled_um = (
        bundled_root / "libraries" / "windows" / "um"
    )

    bundled_ucrt = (
        bundled_root / "libraries" / "windows" / "ucrt"
    )

    required_bundled_files = [
        bundled_lld,
        bundled_msvc / "libcmt.lib",
        bundled_msvc / "libvcruntime.lib",
        bundled_msvc / "oldnames.lib",
        bundled_um / "kernel32.lib",
        bundled_ucrt / "libucrt.lib"
    ]

    missing_files = [
        path for path in required_bundled_files
        if not path.is_file()
    ]

    if not missing_files:
        print("Using bundled Cinder toolchain")

        return (
            str(bundled_lld),
            bundled_msvc,
            bundled_um,
            bundled_ucrt
        )

    # Never silently depend on development tools in packaged mode.
    if getattr(sys, "frozen", False):
        missing = "\n".join(
            str(path) for path in missing_files
        )

        raise RuntimeError(
            "Bundled toolchain is incomplete. Missing files:\n"
            + missing
        )

    # Development fallback
    print("Bundled toolchain incomplete; checking system tools")

    lld_path = shutil.which("lld-link")

    if lld_path is None:
        default_lld = Path(
            r"C:\Program Files\LLVM\bin\lld-link.exe"
        )

        if default_lld.is_file():
            lld_path = str(default_lld)

    if lld_path is None:
        raise RuntimeError("lld-link.exe not found")

    vswhere = Path(
        r"C:\Program Files (x86)\Microsoft Visual Studio"
        r"\Installer\vswhere.exe"
    )

    if not vswhere.is_file():
        raise RuntimeError("Visual Studio vswhere.exe not found")

    result = subprocess.run(
        [
            str(vswhere),
            "-latest",
            "-products", "*",
            "-requires",
            "Microsoft.VisualStudio.Component.VC.Tools.x86.x64",
            "-property",
            "installationPath"
        ],
        capture_output=True,
        text=True
    )

    if result.returncode != 0 or not result.stdout.strip():
        raise RuntimeError("Could not locate MSVC installation")

    vs_path = Path(result.stdout.strip())

    msvc_root = vs_path / "VC" / "Tools" / "MSVC"
    msvc_version = find_latest_version(msvc_root)
    msvc_lib = msvc_version / "lib" / "x64"

    sdk_root = Path(
        r"C:\Program Files (x86)\Windows Kits\10"
    )

    sdk_version = find_latest_version(sdk_root / "Lib")

    sdk_um = sdk_version / "um" / "x64"
    sdk_ucrt = sdk_version / "ucrt" / "x64"

    required_system_files = [
        msvc_lib / "libcmt.lib",
        msvc_lib / "libvcruntime.lib",
        msvc_lib / "oldnames.lib",
        sdk_um / "kernel32.lib",
        sdk_ucrt / "libucrt.lib"
    ]

    for file_path in required_system_files:
        if not file_path.is_file():
            raise RuntimeError(
                f"Required linker library not found: {file_path}"
            )

    return lld_path, msvc_lib, sdk_um, sdk_ucrt


def compile_file(source_path, output_path, optimization_level=1):

    if not source_path.is_file():
        raise FileNotFoundError(
            f"Source file '{source_path}' not found"
        )

    source = source_path.read_text(encoding="utf-8")

    # 1. Lexer
    lexer = Lexer(source)
    tokens = lexer.tokenize()
    print("[1/5] Lexer passed")

    # 2. Parser
    parser = Parser(tokens)
    program = parser.parse()
    print("[2/5] Parser passed")

    if not any(fn.name == "main" for fn in program.functions):
        raise RuntimeError("Program must contain fn main()")

    # 3. Semantic checker
    checker = Checker()
    checker.check(program)
    print("[3/5] Semantic checker passed")

    # 4. Generate LLVM IR
    codegen = CodeGen()
    llvm_ir = codegen.generate(program)

    binding.initialize_native_target()
    binding.initialize_native_asmprinter()

    triple = binding.get_default_triple()

    if not triple.startswith("x86_64"):
        raise RuntimeError(
            f"Expected a 64-bit target, got '{triple}'"
        )

    target = binding.Target.from_default_triple()

    target_machine = target.create_target_machine(
        opt=optimization_level,
        codemodel="default"
    )

    module = binding.parse_assembly(llvm_ir)
    module.triple = triple
    module.data_layout = str(target_machine.target_data)

    module.verify()

    print("[4/5] LLVM IR generated and verified")

    tuning_options = binding.PipelineTuningOptions(
        speed_level=optimization_level
    )

    pass_builder = binding.PassBuilder(
        target_machine,
        tuning_options
    )

    module_pass_manager = pass_builder.getModulePassManager()
    module_pass_manager.run(module, pass_builder)

    module.verify()

    print(f"LLVM optimization O{optimization_level} passed")

    # Save LLVM IR
    output_path.parent.mkdir(parents=True, exist_ok=True)

    ir_path = output_path.with_suffix(".ll")
    ir_path.write_text(str(module), encoding="utf-8")

    # Generate native object file
    object_code = target_machine.emit_object(module)

    obj_path = output_path.with_suffix(".obj")
    obj_path.write_bytes(object_code)

    print("[5/5] Native object file generated")

    # Find linker and libraries
    lld_path, msvc_lib, sdk_um, sdk_ucrt = find_toolchain()

    print("Using LLVM linker:", lld_path)

    # Link native executable
    command = [
        str(lld_path),
        str(obj_path),
        f"/out:{output_path.resolve()}",
        "/machine:x64",
        "/subsystem:console",
        "/entry:mainCRTStartup",

        f"/libpath:{msvc_lib}",
        f"/libpath:{sdk_um}",
        f"/libpath:{sdk_ucrt}",

        "/defaultlib:libcmt.lib",
        "/defaultlib:libvcruntime.lib",
        "/defaultlib:libucrt.lib",
        "/defaultlib:oldnames.lib",
        "/defaultlib:kernel32.lib"
    ]

    result = subprocess.run(
        command,
        capture_output=True,
        text=True
    )

    if result.returncode != 0:
        print(result.stdout)
        print(result.stderr)
        raise RuntimeError("Native linking failed")

    print("\nCinder compilation successful!")
    print(f"Optimization: O{optimization_level}")
    print(f"Executable: {output_path}")
    print(f"LLVM IR: {ir_path}")
    print(f"Object file: {obj_path}")


def main():

    argument_parser = argparse.ArgumentParser(
        description="Cinder Native Compiler"
    )

    argument_parser.add_argument(
        "source",
        help="Cinder source file"
    )

    argument_parser.add_argument(
        "-o",
        "--output",
        help="Output executable path"
    )

    argument_parser.add_argument(
        "-O",
        "--opt-level",
        type=int,
        choices=[0, 1, 2, 3],
        default=1,
        help="LLVM optimization level (default: 1)"
    )

    args = argument_parser.parse_args()

    source_path = Path(args.source)

    if args.output:
        output_path = Path(args.output)
    else:
        output_path = source_path.with_suffix(".exe")

    try:
        compile_file(
            source_path,
            output_path,
            args.opt_level
        )

    except Exception as error:
        print(f"\nCinder Error: {error}")
        sys.exit(1)


if __name__ == "__main__":
    main()
