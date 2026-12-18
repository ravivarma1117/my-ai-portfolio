# Prompt 02: Constraints

**Task:** Text Summarization

## Weak prompt (before)
```
summarize this text - <paragraph>
```

## Improved prompt (after)
```
Summarise the text below.

CONSTRAINTS:
- Maximum 60 words
- Exactly 3 bullet points
- No technical jargon
- Do not add facts that are not
  in the text

TEXT: <paragraph>

```

## Scores (1 to 5)
| Tool | Version | Relevance | Format | Tone | Accuracy |
|------|---------|-----------|--------|------|----------|
| ChatGPT | before | 3 | 2 | 1 | 2 |
| ChatGPT | after | 5 | 5 | 3 | 5 |
| Gemini | before | 4 | 1 | 2 | 4 |
| Gemini | after | 5 | 4 | 3 | 5 |
| Claude | before | 3 | 2 | 1 | 3 |
| Claude | after | 4 | 5 | 4 | 5 |
| Copilot | before | 4 | 3 | 4 | 2 |
| Copilot | after | 5 | 3 | 5 | 5 |

## Failure observed
no failure 
## Change made
made into 3 bullet points
## Result after change
Improved 

## Honest conclusion
good output
