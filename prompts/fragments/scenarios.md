## The operator's acceptance scenarios

The codebase's hand-built files and folders, which no run may change, are its operator's:

{{hand_built}}

- A feature file among them, or inside a folder among them, is the operator's specification, in Gherkin.
- Where none is listed, or none is a feature file, there are no operator scenarios and nothing to judge here. This
  silence is safe. Do not treat other feature files as the operator's.
- Where the diff adds or changes a function bound to a Then step of a scenario in a hand-built feature file (with
  pytest-bdd's `@then`, for one), read that feature file from the checkout.
- Where the binding's sentence holds parameters (`parsers.parse`, a regular expression), match it against the
  step's sentence with its parameters filled in.
