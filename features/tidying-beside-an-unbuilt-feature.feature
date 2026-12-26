Feature: A tidy is held to the scenarios that ran before it, not to a feature still waiting for its run
  A tidy changes no behaviour, so it can bind no new scenario. A feature the operator has signed off but no run has
  built yet has no test on main, so every tidy run beside it failed its scenarios check and could never pass (run 295,
  2026-12-25: the feature had to be taken off main until the tidy merged).

  Scenario: A tidy beside a signed-off feature not yet built is accepted
    Given a codebase whose main holds a signed-off feature that no test runs yet
    When a tidy that keeps every other scenario passing runs on it
    Then the tidy is accepted
    And its record names that feature's scenarios as left for the run that builds them

  Scenario: A tidy that breaks a scenario which ran before it is still sent back
    Given a codebase whose scenarios all pass on main
    When a tidy leaves one of those scenarios failing
    Then the tidy is sent back naming that scenario
