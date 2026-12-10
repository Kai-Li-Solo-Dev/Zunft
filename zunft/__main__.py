"""`python -m zunft ...` runs the same CLI as the `zunft` command."""
import sys

from zunft.cli.main import main

if __name__ == "__main__":
    sys.argv[0] = "zunft"
    main()
