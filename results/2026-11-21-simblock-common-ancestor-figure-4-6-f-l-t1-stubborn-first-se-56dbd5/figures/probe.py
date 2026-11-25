import inspect
import abcplot
import matplotlib.pyplot as plt

print("SOURCE_figure\n", inspect.getsource(abcplot.figure))
print("SOURCE_save\n", inspect.getsource(abcplot.save))
print("SOURCE_use_style\n", inspect.getsource(abcplot.use_style))
print("ATTRS", [a for a in dir(abcplot) if not a.startswith("_")])
