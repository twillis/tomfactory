Feature: The operator signs off a codebase's scenarios before they are built
  The operator owns the scenarios. The orchestrator relays them as Markdown and the operator answers in their own
  words (2026-12-24: "relaying MD and me giving you an affirmative"). The factory makes that Markdown from the files,
  keeps a record of what was shown, what the operator said and when, beside the scenarios in the codebase, and builds
  nothing the operator has not signed off ("build should stop if there's no sign off").

  Scenario: Scenarios are shown as Markdown made from their files
    Given a codebase with a feature file of two scenarios, one with examples
    When the orchestrator asks the factory for the feature as Markdown
    Then each scenario is a numbered bold title with its Given, When and Then lines as bullets
    And the examples are shown as a list

  Scenario: A sign-off is recorded beside the scenarios
    Given a feature shown to the operator as Markdown
    When the orchestrator records the operator's sign-off, in the operator's words
    Then the codebase holds a record of the feature's exact text, the Markdown shown, the operator's words and when
    And the record is committed with the feature

  Scenario Outline: A run whose scenarios are not signed off does not build
    Given a codebase with a feature <state>
    When a run is <moment>
    Then it is refused, naming the feature and why

    Examples:
      | state                            | moment    |
      | that was never signed off        | requested |
      | that was never signed off        | approved  |
      | changed since it was signed off  | requested |
      | changed since it was signed off  | approved  |

  Scenario: A run whose scenarios are all signed off builds as before
    Given a codebase whose every feature is signed off as it stands
    When a run is requested and approved
    Then it builds
