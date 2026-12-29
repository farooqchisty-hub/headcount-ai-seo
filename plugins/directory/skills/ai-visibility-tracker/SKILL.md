---
name: ai-visibility-tracker
description: "Checks how often AI assistants such as ChatGPT, Claude, Perplexity and Gemini recommend a brand next to its competitors, and which pages they cite instead. Use when the user asks whether AI recommends them, or wants to track AI visibility over time."
---

# AI Visibility Tracker

**Outcome:** a number the user can trust for how often AI assistants recommend them, and the list of pages those assistants cite instead.

## Step 1: Learn the brand
Ask for the brand name and other spellings, the website, the category in the words a buyer would type, the typical buyers, and up to 10 competitors. If the user has a brief in the project files, read it first and only ask for what is missing.

## Step 2: Write the questions
Write 20 questions a real buyer would type into a chat box:
- About 6 of the "best X for Y" kind, 5 about a problem the product solves, 4 that compare or ask for alternatives, 3 about a use case, and 2 that name the brand.
- One limit per question, such as price, size or place. Leave the brand name out, except in the 2 brand questions.
- Remove questions that ask the same thing twice.

Show the list and change it until the user approves it. Keep the same list every time, or the results cannot be compared.

## Step 3: Collect the answers
Each assistant has to answer for itself. Never guess what another assistant would say, and never fill in a missing answer.
- **Claude:** answer each question with web search on, as if a stranger had asked it, before looking at the brand again. Say in the report that this chat already knows the brand, so Claude's numbers lean in its favour. A new chat with no brand details gives a fairer result.
- **ChatGPT, Perplexity, Gemini:** ask the user to put the questions into each one in a new chat and paste the answers here. If the user has a browser tool connected and asks you to do it, you may use it on their own account.
- Three rounds per question is best, because answers change from one try to the next. With one round, write "one round only, treat as a rough check" at the top of the report.

## Step 4: Score
Keep one row per answer: assistant, question, round, brand named or not, position in the list, tone, competitors named, pages cited. Then work out for each assistant, leaving out the 2 brand questions:
- **Mention rate:** answers that name the brand, divided by all answers. Always show the count too, such as 4 of 18.
- **Top 3 rate:** answers with the brand in the first three places.
- **Share of voice:** brand mentions divided by all mentions of the brand and the listed competitors.
- **Pages cited** in answers where the brand is missing, with the most cited first.

Check every "not named" answer once more for other spellings.

## Step 5: Compare with last time
If there is an earlier report, compare the same questions only. With this few answers, a change of one or two mentions is noise, so call it that. Call a change real only when it is large and shows up in more than one round.

## Step 6: Report
Follow [the report layout](references/report-layout.md). Lead with one number, then the table, then the ten pages to work on, then three next steps. Every number must come from the rows in Step 4.
