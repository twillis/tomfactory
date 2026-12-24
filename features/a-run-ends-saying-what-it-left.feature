Feature: A run ends saying what it left undone
  The final review's send-back for a weak Then step has its own one try, whatever break-hunting used, and an accepted
  run whose findings were left for the merge says so in its end line, so the operator never takes it as clean (seen
  2026-12-23: a run reported "accepted" with its final review's findings unfixed).

  Scenario: The final review's weak Then steps are strengthened even after break-hunting strengthened the tests
    Given a run whose break-hunting has already sent the tests back to be strengthened once
    When the final review finds a Then step that checks less than its sentence says
    Then the tests are sent back to be strengthened, with the review's findings

  Scenario: An accepted run whose findings were left for the merge says so
    Given a run in which a step's findings were recorded and not chased, its tries used
    When the run ends accepted
    Then its end line says it was accepted with findings left for the merge, and names the step
