Feature: Folding a codebase's files
  A large codebase's tree, open in full, overwhelms. Its folders open folded, and the operator opens only the ones
  they want. (The operator, 2026-12-20.)

  Background:
    Given a codebase whose last commit holds "README.md", "app/greet.py" and "app/util/text.py"
    And the factory's runs include run 7 on that codebase
    And the workbench is started for that factory with the token "s3cret"
    And the operator opens it in a browser

  Scenario: A codebase's folders open folded, so only its top level is shown at first
    When the operator chooses the codebase
    Then "README.md" and the folder "app" are shown, and "greet.py" is not

  Scenario: A folder opens and folds again when the operator chooses it
    When the operator chooses the codebase and opens the folder "app"
    Then "greet.py" and the folder "util" are shown, and "text.py" is not
    When the operator chooses the folder "app" again
    Then "greet.py" is no longer shown
