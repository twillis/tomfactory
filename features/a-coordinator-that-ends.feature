Feature: A coordinator that ends without finishing its reply
  If the coordinator ends before its reply is finished (it crashed, or was killed), the conversation is never left
  waiting for a reply that will not come.

  Background:
    Given the workbench is started for a factory with the token "s3cret"

  Scenario: The conversation says the coordinator ended, and is no longer replying
    Given the operator has sent "what's next?"
    When the coordinator ends before its reply is finished
    Then the conversation shows that the coordinator ended before it finished replying
    And the conversation is no longer replying

  Scenario: The next message starts the coordinator again, carrying on the same session
    Given the operator has sent "what's next?" and the coordinator ended before its reply was finished
    When the operator sends "try again"
    Then a coordinator is started again, carrying on the session the conversation began in
    And "try again" is sent to it
