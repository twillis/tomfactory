Feature: A first look
  Someone who has just installed the factory opens the workbench before any run exists, then starts runs through the
  coordinator and watches them in the page. The page must make sense from the first moment: no errors on a factory
  with nothing in it yet, runs that appear without reloading, and a badge that says what a waiting run waits for.

  Scenario: A factory with no runs yet opens to an empty page that says how to begin
    Given a factory that has never run, so it holds no database yet
    And the workbench is started for that factory with the token "s3cret"
    When the operator opens the page
    Then the run list is empty and says the factory has no runs yet, and to ask the coordinator to start one
    And the list of codebases is empty
    And no error is shown

  Scenario: A run started after the page opened appears without reloading
    Given the factory holds runs 1 and 2
    And the workbench is started for that factory with the token "s3cret"
    And the operator has opened the page
    When the factory starts run 3
    Then the run list shows run 3 first within 30 seconds, without the page being reloaded

  Scenario Outline: A waiting run's badge says what it waits for
    Given the factory holds run 4, waiting for <what>
    And the workbench is started for that factory with the token "s3cret"
    When the operator opens the page
    Then run 4's badge says "<badge>", not its state

    Examples:
      | what                              | badge                 |
      | answers to 2 questions            | waiting for answers   |
      | agreement to its plan             | waiting for agreement |
      | approval of the plan it agreed to | waiting for approval  |

  Scenario: A run not waiting for anyone keeps its state or outcome on its badge
    Given the factory holds run 5, building, and run 6, accepted
    And the workbench is started for that factory with the token "s3cret"
    When the operator opens the page
    Then run 5's badge says "working" and run 6's says "accepted"
