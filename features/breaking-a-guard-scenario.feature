Feature: An operator's scenario that guards existing behaviour is given a break like any other
  FR-194 rejects a run when a scenario of the operator's it bound fails under no break of its code. A scenario that
  held before the run (a guard) is named in the test writer's already_true, and the break proposer is told to give no
  break to a test named there, so no break ever reaches a guard scenario and the run is rejected though its steps
  check what they say (runs 263 and 266, 2026-12-20, each checked by hand).

  Scenario: The break proposer is asked for a break of a guard scenario
    Given a run whose test writer named one of the operator's scenarios in already_true
    When the break proposer is asked for its breaks
    Then it is asked to give that scenario a break that bypasses, in the run's code, the behaviour it guards

  Scenario: A guard test that is not one of the operator's scenarios still gets no break
    Given a run whose test writer named a test of its own, not one of the operator's scenarios, in already_true
    When the break proposer is asked for its breaks
    Then it is still told to give that test no break
