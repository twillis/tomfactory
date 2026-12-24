Feature: Taking a plan's note into the build without planning again
  A note raised on a plan and not taken reaches the build today only through another round of planning, about $1-4
  each time (2026-12-23). The operator may take chosen notes when agreeing to the plan.

  Scenario: Notes raised on a plan can each be named
    Given a plan with notes raised and not taken
    When the operator reads the plan
    Then each note has a number to name it by

  Scenario: The operator agrees to a plan, taking a note, and no planning round is run
    Given a plan with notes raised and not taken
    When the operator agrees to it, taking one note by its number
    Then the plan is agreed without another round of planning
    And the test writer and the builder are given that note as part of the plan
