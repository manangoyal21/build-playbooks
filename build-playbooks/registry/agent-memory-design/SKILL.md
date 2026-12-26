---
name: agent-memory-design
description: Design the memory of an AI agent so it remembers facts, past runs and lessons across sessions without overflowing its context window. Use when building agent memory, long-term memory, a memory store, context management for long chats, deciding what to keep in the prompt, retrieving past memories, or letting an agent learn from feedback between runs.
pitch: Split agent memory into working, facts, past runs and rules, keep a small core in the prompt, retrieve the rest by recency, importance and relevance, and turn feedback into short written lessons.
triggers: agent memory, long-term memory, memory store, context window, context management, remember across sessions, retrieval, memory stream, reflection, lessons, learn from feedback, episodic, semantic, procedural, working memory, summarize history
asks:
  - bot forgets what I told it
  - agent doesn't remember users between sessions
  - remember things from last week's conversation
  - save user preferences so the assistant knows them next time
  - conversation too long and it runs out of tokens
  - chat history doesn't fit, what should I keep and what should I drop
  - summarize old messages to save space
  - assistant loses track of earlier messages in a long chat
  - make the agent learn from its past mistakes
  - it repeats an error I already corrected
  - give my AI a long term memory
  - where should an agent store facts about each customer
  - user has to repeat themselves every time they come back
  - token bill grows because we resend the whole chat history
  - My tutor starts from lesson one after school holidays
  - Our support bot suggests the repair we ruled out yesterday
  - Can the trip planner carry open plans across new chats
  - My writing assistant keeps using a nickname I replaced
  - The shop helper offers wool again after my last return
  - The intake helper asks returning patients for their usual pharmacy again
  - Can the coding helper pick up where I left off yesterday
  - My sales assistant needs to know which offers we already rejected
  - The personal planner keeps bringing up a goal I dropped months ago
  - Our coaching bot should remember progress even if the device changes
  - The assistant recalls a practice quiz but loses my exam date
  - My bot mixes what two family members told it in separate chats
  - The invoice helper forgot our usual billing address after a restart
  - Can our recruiter resume a paused candidate chat next month
  - My homework helper still thinks I struggle with fractions after passing
  - Long design chats lose the first decisions before we finish
  - The game guide forgets which routes I explored last night
  - Previous chats bury the one promise the bot needs to keep
  - The home assistant should keep my new routine after I change it
  - Can my news reader avoid suggesting stories I dismissed yesterday
  - The event helper acts like our returning volunteers are all new
  - My meal planner remembers breakfast but forgets long term food restrictions
  - Our repair assistant forgets which parts worked in earlier visits
  - My gardening bot should carry what worked last season into spring
papers:
  - 2309.02427 | Cognitive Architectures for Language Agents (CoALA)
  - 2310.08560 | MemGPT: Towards LLMs as Operating Systems
  - 2304.03442 | Generative Agents: Interactive Simulacra of Human Behavior
  - 2303.11366 | Reflexion: Language Agents with Verbal Reinforcement Learning
---

# Agent memory design: what to keep, where, and how to get it back

## Rules
1. **Split memory into four kinds.** Working memory is what the agent holds right now. Long-term memory has three parts: semantic (facts about the world), episodic (what the agent did before) and procedural (the rules and code that drive it).
2. **Name every memory action as a read or a write.** Retrieval reads long-term memory, reasoning updates working memory, learning writes to long-term memory.
3. **Keep a small core in the prompt and the rest outside, moved in on demand.** Data outside the prompt has to be fetched in by an explicit call before the model can use it.
4. **When the prompt fills up, evict old messages into a running summary and warn the agent.** Tell the agent how close it is to the limit so it can manage its own memory.
5. **Retrieve by recency, importance and relevance together.** Min-max scale each score before combining them.
6. **Reflect now and then.** Turn many raw memories into a few higher-level conclusions and store them back as memories.
7. **Turn feedback into a short written lesson the next run reads.** Keep only the last 1-3 lessons in the prompt. This took one agent to 91% on a coding benchmark.
8. **Guard writes to procedural memory.** Changing the agent's own rules or code is the riskiest kind of learning. Have a person or a test approve it.

## Steps
### 1. Map what the agent must remember
List what it needs right now (working), facts it should know (semantic), past runs it should recall (episodic) and rules it follows (procedural).

### 2. Decide what stays in the prompt
Keep the system rules, a short working context and recent messages in the prompt. Everything else goes to outside storage with a search call.

### 3. Add the read and write calls
Give the agent tools to search outside storage, load a result into the prompt, and write a new fact or lesson. Log every write.

### 4. Set the overflow rule
Pick a token limit. When it is reached, move the oldest messages out, fold them into a running summary and warn the agent.

### 5. Score memories for retrieval
Score each memory on recency (decays over time), importance (ask the model for a number when it is stored) and relevance (similarity to the current query). Scale each to 0-1 and add them.

### 6. Add reflection and lessons
On a trigger (enough important new events, or a failed run), have the model write a few conclusions or a lesson. Store them as memories. Keep the lesson buffer small.

### 7. Gate rule changes
Changes to procedural memory (prompts, rules, code) go through a review or a test before they take effect.
