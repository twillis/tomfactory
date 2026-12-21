Feature: A break runs only the tests that judge it, and converge's send-back is its own
  try_breaks runs every test file the run changed for each break (FR-185), though only the break's own test and the
  operator's scenarios are read after it: the test to judge the break, the scenarios for FR-194. On a target codebase
  measured 2026-12-21, one break's run took 251 s with the run's 35 test files and 15 s with the break's test file and
  the scenario glue alone; 67 breaks took 261 minutes. And converge's send-back of unbuilt work to the build (at most
  once) is counted against every time the build ran, so a build that was retried before its tests passed is never
  sent back: the run ends accepted with the work unbuilt.

  Scenario: A break runs its own test's file and the operator's scenarios, not the run's other test files
    Given a run that changed three test files: one binding the operator's scenarios, and two others
    And a break proposed for a test in one of the two others
    When the break is tried
    Then the tests run under it are that test's file and the file binding the operator's scenarios, not the third

  Scenario: A scenario that fails under another test's break still counts as fallen under a break
    Given a run whose bound scenario fails only under a break proposed for a test in another file
    When the breaks are tried
    Then the scenario is counted as having failed under a break

  Scenario: A break whose test cannot be traced to one of the run's test files runs them all, as today
    Given a break proposed for a test the factory cannot trace to one of the run's test files
    When the break is tried
    Then every test file of the run runs under it

  Scenario: Converge sends unbuilt work back to the build though the build had been retried
    Given a run whose build ran three times before its tests passed
    When converge finds work unbuilt
    Then the build runs again, told what converge found

  Scenario: Unbuilt work converge finds a second time is left for the review
    Given a run converge has already sent back to the build once
    When converge finds work unbuilt again
    Then the run goes on to the retro with the finding recorded, and the build does not run again
