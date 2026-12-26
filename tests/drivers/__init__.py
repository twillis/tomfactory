"""Drivers (FR-206): the code that reaches the system for the scenarios. Scenario glue and the step vocabulary are to
reach the system only through these. Every scenario glue file reaches the system only through them (runs 295, 297 and
298), and reads only the named values they return. No driver's name begins with `test`: red runs a file by path, and
pytest would collect it as a test."""
