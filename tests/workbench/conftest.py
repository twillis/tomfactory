# The workbench's fixtures live in its drivers (tests/drivers/workbench/) and are brought in here.
# Importing page_in_browser loads playwright for every workbench test, which is harmless: it is installed.
from tests.drivers.workbench.app import claude, clone, factory, start  # noqa: F401 (fixtures)
from tests.drivers.workbench.codebase import codebase  # noqa: F401 (fixture)
from tests.drivers.workbench.page_in_browser import serve, served  # noqa: F401 (fixtures)
