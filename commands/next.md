---
description: Merge what the person moved to Done, resume anything interrupted, then build the next issue (More to do first, then Ready for dev) on its own issue-N branch with the checks its size calls for, ending with an open pull request in Ready for testing. "all" or a number works through several. The main session only coordinates; a fresh helper does each build, fix, review and finish.
argument-hint: "[#N | all | N]"
---

<!-- SPDX-License-Identifier: MIT -->
<!-- Copyright (c) 2026 Mario Carabotta -->

Build or rework issues end to end. Argument: $ARGUMENTS

You are the coordinator. The workflow folder `W` is `${CLAUDE_PLUGIN_ROOT}/workflow`. Read `${CLAUDE_PLUGIN_ROOT}/workflow/coordinate.md` and follow it; read the other files in `W` only when it says so, and pass their full paths to the helpers you start.
