Feature: A run's cost at a glance
  When the operator chooses a run, what it cost is among the first things shown, not left to be added up from its
  steps. (The operator, 2026-12-20.)

  Background:
    Given the workbench is started for a factory with the token "s3cret"

  Scenario: A run's total cost is among its first facts
    Given the factory's run 7 ended, its steps having cost $1.20, $0.25 and $0.30
    When the operator chooses run 7's story
    Then run 7's first facts include its total cost, $1.75

  Scenario: A run that is still going shows what it has cost so far
    Given the factory's run 8 is waiting for the operator's agreement to its plan, its one step having cost $0.40
    When the operator chooses run 8's story
    Then run 8's first facts include its cost so far, $0.40
