import abcplot, inspect

raise RuntimeError("SIG=" + str(inspect.signature(abcplot.figure)) + " DIR=" + str([d for d in dir(abcplot) if not d.startswith('_')]))
