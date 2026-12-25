Feature: A run builds its scenarios one at a time
  The operator, 2026-12-23: "one scenario per run. small steps that can be confirmed matching the executable spec";
  and 2026-12-25, "a": the run is planned once, then built scenario by scenario, so a wrong turn is found at the
  scenario where it happened, while it is small. The reviews still look at the whole run once, at its end.

  Scenario: Each scenario is built and committed before the next is started
    Given a run whose request names a feature of three scenarios
    When the run is built
    Then each scenario in turn fails before its build and passes after it, in the order the feature gives them
    And each scenario's build is a commit of its own on the run's branch, naming the scenario

  Scenario: A scenario whose build fails is sent back on its own
    Given a run that has built its first scenario
    When the build of its second scenario leaves that scenario failing
    Then only the second scenario's build is tried again
    And the first scenario's commit is kept as it was

  Scenario: A scenario's build that breaks an earlier scenario is sent back
    Given a run that has built its first scenario
    When the build of its second scenario makes the first scenario fail
    Then the second scenario's build is sent back, naming the first scenario

  Scenario: The run's record shows each scenario's steps
    Given a run that has built its scenarios one at a time
    When the operator reads the run's record
    Then each scenario is shown with its failing result, its passing result and its commit

  Scenario: A run with no scenarios to build is built as before
    Given a tidy run, which binds no scenarios
    When the run is built
    Then it is built in one step, as before
