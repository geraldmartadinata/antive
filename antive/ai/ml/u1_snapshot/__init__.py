"""Route the byte-identical U1 files to their original, unmodified V4 core."""
if "." in __package__:
    from .. import antive_intent
else:
    import antive_intent

import sys
sys.modules[__name__ + ".antive_intent"] = antive_intent
