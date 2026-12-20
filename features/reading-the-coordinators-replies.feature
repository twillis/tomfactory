Feature: Reading the coordinator's replies
  The conversation sits in a narrow column. The operator sees that the coordinator is working while it works, and
  reads its replies rendered, as every other markdown on the page is (the operator's ruling of 2026-12-17). (The
  operator, 2026-12-20.)

  Background:
    Given the workbench is started for a factory with the token "s3cret"
    And the operator opens it in a browser

  Scenario: While the coordinator works on a reply, the conversation says so
    When the operator sends "what's next?" and the coordinator has not yet replied
    Then the conversation shows that the coordinator is working
    When the coordinator's reply ends
    Then the conversation no longer shows that the coordinator is working

  Scenario: A reply's markdown is shown rendered, with its source a toggle away
    When the operator sends "what's next?" and the coordinator replies "**Run 246** is next:\n\n- build\n- test"
    Then the reply shows "Run 246" in bold, and "build" and "test" as a list
    And the reply's source shows "**Run 246**" as it was written

  Scenario: A reply's markdown cannot run anything in the page
    When the operator sends "what's next?" and the coordinator replies "<img src=x onerror=\"document.title='taken'\">"
    Then the page's title is still "Workbench"
