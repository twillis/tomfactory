Feature: The documenter's searches are usable and its account is shown
  The documenter's first search over a whole codebase came back too large to use, because the history files name
  everything, and its log ended announcing an account that the step's view did not show (2026-12-23).

  Scenario: The documenter is told to leave the history out of its searches
    When the document step's prompt is written
    Then it tells the documenter to leave the run records, retros and earlier changelog entries out of its searches

  Scenario: The documenter's account is shown with its step
    Given a document step that has finished with an account for the operator
    When the operator looks at that step, while the run is still going
    Then the account is shown there
