import sys
from supergenpass.__main__ import main

# The executable is windowed, so with no arguments it opens the GUI;
# any arguments are forwarded to the module entry point, the same one
# used by `py -m supergenpass`.
main(sys.argv[1:] or ['-g'])