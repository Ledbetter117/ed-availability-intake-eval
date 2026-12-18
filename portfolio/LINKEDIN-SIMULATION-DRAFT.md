# LinkedIn draft - simulation edition

I set the question and the scope for a small simulation study: when a vision model reads a staff availability calendar, does it keep the dates, the availability marks and the notes intact?

The study used 12 fictional calendars, each rendered three ways (typed, in a handwriting font, and as a degraded copy of the handwriting-font image), for 36 images. One local model received each image once. The plan, the reference answers, the prompt and the scorer were frozen before any model call.

Exact recovery of the full calendar was 4 of 12 typed, 3 of 12 handwriting-font and 3 of 12 degraded. Fifteen of the 36 answers failed the required output format, most of them because the model returned the calendar's own codes (NOC, X, A) in place of the status words the format asked for. Which matters for anyone building this kind of intake: in the 21 answers that met the format, 607 of 618 day statuses were correct, every non-empty note came through, and no unavailable day was returned as available. The rejected answers were not scored cell by cell, so the study cannot say how well they read the images. I did that breakdown after the results were in, and the report labels it that way.

This is a simulation. A handwriting font is not a person's handwriting, and twelve calendars with one model do not support claims about real staffing or clinical use. The original human-photograph study remains a separate project.

The code and much of the writing were produced with AI assistance. The images, reference answers, raw model responses, tests and scoring code are all in the repository.

Code and report: https://github.com/Ledbetter117/ed-availability-intake-eval

Draft only. Not posted.
