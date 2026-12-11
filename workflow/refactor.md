<!-- SPDX-License-Identifier: MIT -->
<!-- Copyright (c) 2026 Mario Carabotta -->

# Refactor issues (for the builder)

Issues labelled `refactor` (proposed by refactor-scout through /enamelware:tidy, approved by the person moving them to Ready for dev) change how the code is organised, never what it does. On top of `build.md`:

- **Tests pass before:** right after the plan, run the quick check on the fresh branch before changing anything, naming the checks for the code the refactor touches. If it fails, the issue is Blocked ("the tests already fail before the refactor"); never refactor on a failing suite.
- **Tests first:** if the issue's "How the tests cover it" names behaviour without a test, add those tests first and see them pass on the unchanged code.
- **Behaviour stays the same:** nothing anyone sees or does changes, no public name (token, class, attribute, function) is renamed, there is no version bump, and no existing test is loosened or removed (tests may be added or moved, checking the same things). Anything else is a hard stop: a change nobody asked for.
- **Things to try** in the notes for testing are a short smoke check: "nothing visible should change".
