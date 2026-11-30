from importlib import import_module
from importlib.metadata import PackageNotFoundError, version
import platform
import sys


def main() -> None:
    print(f"Python: {platform.python_version()}")
    print(f"Executable: {sys.executable}")

    packages = (
        ("pandas", "pandas"),
        ("numpy", "numpy"),
        ("scikit-learn", "sklearn"),
        ("jupyter", "jupyter"),
    )
    for package, module in packages:
        try:
            import_module(module)
            package_version = version(package)
        except PackageNotFoundError:
            print(f"{package}: not installed")
            raise
        print(f"{package}: {package_version}")


if __name__ == "__main__":
    main()
