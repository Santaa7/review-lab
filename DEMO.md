# Video walkthrough · about two minutes

The screen recording is an automated walkthrough of index.html. Each section below matches one part of the video, with the narration I recorded over it.

**0:00 · Title on screen.** “AI assistants don't just chat anymore. They take actions, like sending email for you. So here's my question: what happens when an assistant has the right permissions, passes its tests, gets your approval once, and still sends your message twice? That's what Review Lab checks.”

**0:16 · Original, Exact approved reply selected.** “This is the original assistant from my course project. Ralphie is the fictional student it works for. Each row is a situation, like a reply that's still waiting, or one I rejected. Here I approved one reply, and the fake outbox got exactly one. All seven checks pass.”

**0:34 · Duplicate delivery.** “Now I deliberately planted a bug in a copy of the reply tool. Look at the rule on the right: it still says approval, so the setting looks perfect, and the course's own test still passes. But the outbox tells a different story: one approval, two messages. All three scenarios with an approved send catch it, and the four that should send nothing still send nothing.”

**0:59 · Changed rule, then Restored.** “Separately, I tried a different mistake: switching the rule from approval to automatic. Now six checks fail, all for that one reason, because nothing waits for me anymore. The course test still passes, because it brings its own rule to test the approval gate by itself. When I restore the original files, we're back to seven out of seven.”

**1:20 · Check a policy.** “This second tab runs live, right in the browser. I tell it replies should need my approval, then check a rules file. It catches that send_reply is set to automatic, warns me about other automatic tools, and the preview shows exactly what the corrected file would look like before I download anything.”

**1:42 · Back to Original.** “So the big takeaway: a correct setting and a passing test aren't proof. You have to measure what the agent actually does. Next, I'd test that the person you approved a reply to is the one who actually receives it.”
