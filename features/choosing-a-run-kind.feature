Feature: A request that changes no behaviour is offered a tidy
  A change run must start from a test that fails, so a tidy sent as a change fails at its first test step (seen
  2026-12-24, caught only at the plan).

  Scenario: A change request that says it alters no behaviour is asked about first
    Given a request sent as a change that says it alters no behaviour
    When planning starts
    Then before any plan the operator is asked whether it should be a tidy of the code or of the tests
