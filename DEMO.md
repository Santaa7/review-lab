# Video walkthrough · approximately two minutes

**Open index.html on Original, with Exact approved reply selected.** “What happens when an AI assistant has the right permission setting, passes its existing tests, gets your approval once, and still sends your message twice? Review Lab checks for exactly that. This is the original assistant from my course project. I approved one reply and the mock outbox recorded one. All seven checks pass.”

**Point to the eyebrow line.** “Ralphie is the fictional student this assistant works for. The course gave us the approval gate and the reply tool. I wrote the rules and used AI to help build this independent test.”

**Select Duplicate delivery.** “I deliberately put a bug in a copy of the reply tool. The approval rule is identical. The gate still lets through one approved call. Look at the outbox. Two messages. That’s why I measure the actual result. Three scenarios involve an approved send, so this one bug shows up three times.”

**Select Changed rule, then Restored.** “I also tried a separate mistake, switching approval to automatic. Six scenarios failed. The course test still passed because it supplies its own approval rule and fake tool. It isolates the gate. My check includes the configured rule and reply function. Restoring both files brings us back to seven passes.”

**Open Check a policy.** “This part runs live in the browser. I tell it sending requires approval, check the sample JSON, then preview the corrected file and recheck it.” Click Check send_reply, then Preview fix and recheck. “That verifies the setting. The duplicate example shows why I still need to run the outbox checks.”

**Close.** “All delivery was simulated. I’d next check whether the recipient shown during approval is still the recipient at delivery.”
