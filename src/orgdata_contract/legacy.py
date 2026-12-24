"""The 0.x index models, re-exported from orgindex-schema while the 0.x shape still changes.

One definition keeps the classes identical across both import paths, so an isinstance check passes
whichever path created the object. orgindex-schema receives 0.x changes on its release-0.1 branch,
and both freeze when the last supported 0.x shape is declared (OCPCRT-1035).
"""

import orgindex_schema
from orgindex_schema import *  # noqa: F403

__all__ = list(orgindex_schema.__all__)
