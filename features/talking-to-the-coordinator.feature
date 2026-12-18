Feature: Talking to the coordinator
  The operator talks to the factory's coordinator from the workbench's page. The workbench owns the coordinator's
  session: it keeps one running, and the page is a client of it, never a second driver.

  Background:
    Given the workbench is started for a factory with the token "s3cret"

  Scenario: The first message starts the coordinator, with the factory's own first prompt
    When the operator sends "what's next?"
    Then one coordinator is started, in the folder the workbench was started from
    And its first prompt is the factory's coordinator command with "what's next?" as the words typed
    And the reply is shown in the conversation

  Scenario: Later messages go to the same coordinator
    Given the operator has sent "what's next?" and had its reply
    When the operator sends "approve it"
    Then no second coordinator is started
    And "approve it" goes to the coordinator already running

  Scenario: The reply appears as it is written
    When the operator sends "what's next?" and the coordinator replies in two pieces, "Run " and "246."
    Then the page is given "Run " and then "246." before the reply ends
    And the conversation shows "Run 246." once the reply has ended

  Scenario: Each reply shows what it cost
    When the operator sends "what's next?" and the coordinator's reply ends having cost $0.04
    Then the reply is shown with its cost, $0.04

  Scenario: One message at a time
    Given the coordinator is still replying to "what's next?"
    When the operator sends "and then?"
    Then "and then?" is refused with "the coordinator is still replying"
    And nothing more is sent to the coordinator

  Scenario: Opening the page again shows the conversation so far
    Given the operator has sent "what's next?" and had the reply "Run 246."
    When the operator opens the workbench again
    Then the conversation shows "what's next?" and then "Run 246."

  Scenario: Restarting the workbench carries on the same conversation
    Given the operator has sent "what's next?" and had its reply
    And the workbench has been stopped and started again
    When the operator sends "and then?"
    Then the coordinator started carries on the session the conversation began in

  Scenario: A step the coordinator was not allowed is shown, not hidden
    When the operator sends "push it" and the coordinator was refused a command
    Then the conversation shows that the coordinator was refused that command

  Scenario: Stopping the workbench stops its coordinator
    Given the operator has sent "what's next?" and had its reply
    When the workbench is stopped
    Then no coordinator it started is left running

  Scenario Outline: The conversation answers only the operator's own browser, with the token
    When the conversation is asked to <what> <how>
    Then it is refused, and nothing about the conversation is in the reply
    And nothing is sent to the coordinator

    Examples:
      | what                  | how                    |
      | take a message        | without a token        |
      | take a message        | with the token "guess" |
      | show the conversation | without a token        |
