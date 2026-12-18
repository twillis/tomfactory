Feature: Reading a run's story
  Beside a run's changes, the operator reads what the factory made of it: what was asked, the plan and how it was
  settled, the questions and their answers, each step, and how it ended. The workbench reads the factory's own
  record of the run, and changes nothing.

  Background:
    Given the factory's run 7 was asked "Add a farewell page."
    And it was planned twice: version 1 sent back with "Name the route /bye.", version 2 agreed
    And it asked "Which route?" and was answered "a, /bye" by the operator
    And its steps were "build", which failed and then passed on its second try, and "test", which passed
    And it ended accepted, "the tests pass and the review found the result matches the request"
    And the workbench is started for that factory with the token "s3cret"

  Scenario: Choosing a run shows how it ended, beside what it was asked
    When the operator chooses run 7's story
    Then it shows run 7 was asked "Add a farewell page."
    And it shows run 7 ended accepted, with "the tests pass and the review found the result matches the request"

  Scenario: The plan is shown as it was agreed, and each version before it with how it was settled
    When the operator chooses run 7's story
    Then the plan shown first is version 2, agreed
    And version 1 is shown as sent back, with "Name the route /bye."

  Scenario: Each question is shown with its answer, and who answered it
    When the operator chooses run 7's story
    Then "Which route?" is shown, answered "a, /bye" by the operator

  Scenario: Each step is shown in order, with every try, whether it passed, how long it took and what it cost
    When the operator chooses run 7's story
    Then the steps are shown in order: "build" failed, "build" passed on its second try, then "test" passed
    And each shows how long it took and, where the factory recorded one, what it cost

  Scenario: A smell found by a step is shown with that step
    Given run 7's "test" step found the smell "the tests added 320 lines; the budget is 300"
    When the operator chooses run 7's story
    Then the "test" step shows the smell "the tests added 320 lines; the budget is 300"

  Scenario: A run still waiting says what it waits for
    Given the factory's run 8 is waiting for the operator's agreement to its plan
    When the operator chooses run 8's story
    Then it shows run 8 is waiting for the operator's agreement to its plan

  Scenario: A run the factory does not hold is not found
    When the page is asked for run 99's story
    Then it is not found, and nothing about any run is in the reply

  Scenario: Only the operator's own browser, with the token, is answered
    When the page is asked for run 7's story without a token
    Then it is refused, and nothing about the factory's runs is in the reply
