# Video walkthrough · about two minutes

The screen recording is an automated walkthrough of index.html. Each section below matches one part of the video, with the narration I recorded over it.

**0:00 · Title on screen.** "What happens when an AI assistant has the right permissions, passes its tests, gets your approval once, and still sends your message twice? Review Lab checks exactly that."

**0:16 · Original, Exact approved reply selected.** "This is the original assistant from my course project. Ralphie is the fictional student it works for. I approved one reply, and the mock outbox got exactly one. All seven checks pass."

**0:34 · Duplicate delivery.** "Now I planted a bug in a copy of the reply tool. The approval rule hasn't changed, and the course test still passes. But look at the outbox: one approval, two messages. Every scenario with an approved send catches it."

**0:59 · Changed rule, then Restored.** "Separately, I switched the rule from approval to automatic. Six checks fail for that one reason. The course test still passes, because it brings its own rule to test the gate alone. Restoring everything gets seven out of seven again."

**1:20 · Check a policy.** "This part runs live in the browser. I say replies need my approval and check a rules file. It catches that send_reply is set to automatic, and the preview shows the corrected file."

**1:42 · Back to Original.** "A correct setting isn't proof. Review Lab measures what the agent actually does. Next, I'd test that the approved recipient is the one who gets the reply."
