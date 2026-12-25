Feature: A scenario that guards what is already there passes red on its own tests
  Run 294, 2026-12-25: a scenario whose new tests all pass before the build, each named by the test writer as a guard
  on existing behaviour, could never pass red. Red fell back to the whole suite, about eight minutes, which passed,
  so red failed; three times in one run, and the test writer invented a failing test to get through. The operator,
  2026-12-25: focused tests for each scenario for quickness, the whole suite at review time.

  Scenario: A scenario whose new tests are all guards passes red
    Given a run building a scenario whose new tests all pass before the build
    And the test writer named each of them as a guard on existing behaviour
    When red runs the scenario's tests
    Then red passes without running the whole suite

  Scenario: A passing test not named as a guard is sent back without the whole suite
    Given a run building a scenario whose new tests all pass before the build
    And the test writer named only some of them as guards
    When red runs the scenario's tests
    Then the tests are sent back, naming each passing test not named as a guard
    And the whole suite is not run
