---
name: write
description: Use when writing, drafting, rewriting, editing, tightening, replying to, summarizing or checking any text another person will read or that goes out in the user's name, such as chat messages, GitHub issues, PRs and comments, emails, docs, READMEs, forms, applications and posts.
---

# Write

Write like one smart person with one point, talking to one reader. Every sentence earns its place. For anything in the user's name, use the voice described in their CLAUDE.md.

This skill is the default. When the user has their own skill for the kind of writing at hand, such as Slack messages or Google Docs, use that skill and not this one. If that skill sends you here for part of its rules, follow them, and that skill wins where the two differ.

## Before drafting

- Who reads it, and what do they need first? Skip what they already know.
- What is the one point? If it does not fit in one sentence, you are not ready.
- What are you cutting? Weak drafts keep everything.
- Write fresh for this reader. A template says what to cover, not which headers to use.

## Always

- Check every factual claim against the real data before the draft reaches the user. Mark what you could not check, or leave it out.
- Lead with the point. If deleting the first sentence loses nothing, delete it.
- Concrete over abstract: a name, a version, the specific failure. "Slow" becomes "took nine minutes".
- Take a position when one option is better. Say uncertainty once, plainly.
- Vary sentence length, and keep most sentences plain.
- End on content: the strongest line, a real question or a concrete offer. Then stop.
- No em dashes, en dashes or semicolons. No arrows in prose, no "e.g." or "i.e.", no emojis, no "!!".
- No bold or headers in text that gets pasted into chat, email or a form.

## Sound human, not generated

- No forced antithesis ("not X, it's Y"), bridge sentences ("here's where it gets interesting"), meta-commentary ("in this message I will"), rule-of-three padding, reversal aphorisms, credential stacks, rhetorical questions, praise, motivational tone or politeness closers ("happy to chat").
- In a batch, no two pieces share an opener, a closer or a lead example.
- Never use: leverage, utilize, delve, robust, seamless, comprehensive, holistic, cutting-edge, innovative, transformative, game-changing, synergy, empower, unlock, passionate about, proven track record, results-driven, "it is worth noting", "in today's world", "at the end of the day", "needless to say", ship or shipped (say merged, released or kept), nit, LGTM.
- Prefer plain words (use, to, because, now, but, also) and verbs over abstract nouns.

## By channel

- **Chat:** about 5 to 7 lines on one topic. The answer first, one or two bare examples, then a direct question when you need an answer. No headers, bold, commit hashes or @mentions unless asked. Full hostnames and IPs. Where links do not render, give plain text plus a list of which words get which checked URL.
- **GitHub comments:** short, and only about what the pushed commits fix or the open question. Open with the finding, end with "next: ...". Proof is `$ command` lines with real output in fenced blocks, trimmed with "(output trimmed)". Code as permalinks with the full commit sha, each on its own line, checked to load and to show the intended lines. The problem comment (the repro and the cause) and the fix comment (posted after the push: the permalink, the "after" output, why this fix, what is left) are separate. Show a comment in chat inside a 4-backtick fence so its inner fences survive.
- **Issues and PR descriptions:** an issue says what was asked, by whom and why. A PR says in one sentence what it does, then bullets: what is in it, what was tested for real, what is not in it yet. No file-by-file lists or commit hashes.
- **Emails:** facts, questions and commitments only. No justifications or softeners.
- **Docs and READMEs:** concise, and each one makes sense on its own.
- **The user's own draft:** keep their wording. Fix only wrong facts.

## Final check

Search the draft for em dashes, en dashes and semicolons: zero hits. Read it aloud as the writer. If it sounds like a polished stranger or a chatbot, rewrite it.
