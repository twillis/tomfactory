Feature: Keeping the docs true
  Every change leaves the codebase's documentation true, not only logged: the documenter fixes what the change made
  untrue, the final review sends a doc it can show is untrue back to the documenter, once, and a test catches a doc
  that names a command, setting or step the factory does not have.

  Scenario: The documenter is asked to make the docs true, not only to log the change
    Given a run on a codebase whose documentation is its README and its docs folder
    When the document step's prompt is written
    Then it asks the documenter to find what the change made untrue in the codebase's documentation, and fix it
    And it still asks for the change's entry in the changelog

  Scenario: A new codebase's documenter may change its README
    When a new codebase is made with factory init-target
    Then its documenter may write README.md, as well as docs/ and CHANGELOG.md

  Scenario: The final review names a doc the change made untrue
    When the review step's prompt is written
    Then it asks the reviewer to name each doc that says something the change made untrue, with the claim

  Scenario: A doc the change made untrue goes back to the documenter once
    Given a final review that names a doc the change made untrue
    When the run carries on
    Then the documenter is asked once more, with the doc and the claim the review named
    And the change is reviewed again

  Scenario: A doc still untrue after the documenter's second try rejects the run
    Given a documenter already sent back once for an untrue doc
    When the final review names an untrue doc again
    Then the run is rejected, saying which doc is still untrue

  Scenario Outline: The docs name nothing the factory does not have
    Given the README and the manual
    Then every <kind> they show in a code block is one the factory has

    Examples:
      | kind                                 |
      | factory command                      |
      | setting in a .factory.toml           |
      | step in the manual's table of steps  |

  Scenario Outline: A doc that names something the factory does not have is caught
    Given a doc whose code block shows <named>
    When the docs are checked
    Then the check names <named> as not the factory's

    Examples:
      | named                       |
      | factory frobnicate          |
      | frobnicate = true           |

  Scenario: A sentence that begins with "factory" is not a command
    Given a doc whose prose says "factory reports the functions over a limit", outside any code block
    When the docs are checked
    Then nothing is named as not the factory's
