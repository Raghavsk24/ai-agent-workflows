# [1hr Talk] Intro to Large Language Models

**Channel:** Andrej Karpathy · **Length:** 59:48 · **Link:** https://www.youtube.com/watch?v=zjkBMFhNj_g
**Level:** beginner (a "busy person's intro") · **Assumes:** nothing technical stated

## Overview
Karpathy explains what a large language model (LLM) is, how one is trained, where the technology is heading and what can go wrong. He starts with a concrete model, Llama 2 70B, and shows that it is just a huge file of numbers plus a short program that runs it. He then covers the two training stages that produce a chat assistant, scaling laws, tool use and an "LLM operating system" analogy. The talk closes with three families of security attacks: jailbreaks, prompt injection and data poisoning.

## Key concepts
- **An LLM is two files** ([0:31](https://youtu.be/zjkBMFhNj_g?t=31)): Llama 2 70B is a 140 GB parameters file (70 billion numbers at 2 bytes each) plus about 500 lines of C code that runs it. A laptop can run them with no internet connection.
- **Pretraining is lossy compression of the internet** ([4:40](https://youtu.be/zjkBMFhNj_g?t=280)): training takes roughly 10 TB of text, about 6,000 GPUs, 12 days and about $2 million, and produces the 140 GB file, a compression of roughly 100x. It is lossy, so the model keeps the gist of the text, not exact copies.
- **Next-word prediction** ([6:45](https://youtu.be/zjkBMFhNj_g?t=405)): the network reads a sequence of words and predicts the next one (the example gives "mat" 97% after "cat sat on a"). Doing this well forces it to absorb facts about the world.
- **Dreaming and hallucination** ([9:22](https://youtu.be/zjkBMFhNj_g?t=562)): sampled word by word, the model produces plausible internet documents, such as a fake product page with an invented ISBN. Remembered and invented details look alike.
- **Inscrutable artifacts** ([12:30](https://youtu.be/zjkBMFhNj_g?t=750)): the architecture is fully understood, but how the billions of parameters cooperate is not. The "reversal curse" shows it: GPT-4 names Tom Cruise's mother but not who Mary Lee Pfeiffer's son is.
- **Finetuning makes an assistant** ([14:33](https://youtu.be/zjkBMFhNj_g?t=873)): training continues unchanged but on about 100,000 high-quality question-and-answer conversations written by people following labeling instructions. This changes the format, while the knowledge still comes from pretraining.
- **Comparison labels and RLHF** ([21:23](https://youtu.be/zjkBMFhNj_g?t=1283)): picking the best of several candidate answers is easier for a human than writing one, which enables an optional third stage called reinforcement learning from human feedback.
- **Scaling laws** ([25:33](https://youtu.be/zjkBMFhNj_g?t=1533)): next-word accuracy is a smooth, predictable function of just two numbers, N (parameters) and D (training text), with no sign of topping out. Bigger models on more data improve "for free", which drives the GPU gold rush.
- **Tool use** ([28:07](https://youtu.be/zjkBMFhNj_g?t=1687)): ChatGPT emits special words to call a browser, a calculator, a Python interpreter for plotting, or DALL-E, shown in a demo about Scale AI's funding rounds.
- **System 1 and System 2** ([35:22](https://youtu.be/zjkBMFhNj_g?t=2122)): from *Thinking, Fast and Slow*, quick instinctive thinking versus slow deliberate reasoning. LLMs have only System 1 today, and researchers want to "convert time into accuracy".
- **The LLM as an operating system** ([42:37](https://youtu.be/zjkBMFhNj_g?t=2557)): the model is the kernel, its context window is RAM, and the file system, browser, calculator and other LLMs are peripherals and tools. Closed models (GPT, Claude, Bard) play Windows and macOS, and open Llama-based models play Linux.
- **Security attacks** ([46:14](https://youtu.be/zjkBMFhNj_g?t=2774)): jailbreaks bypass refusals by role-play, base64 text or optimized "universal suffixes"; prompt injection hides instructions in images, web pages or shared documents; data poisoning plants a trigger phrase ("James Bond") during training that corrupts the model's answers.

## Lesson outline
- [0:20](https://youtu.be/zjkBMFhNj_g?t=20) **LLM inference**: the two files.
- [4:17](https://youtu.be/zjkBMFhNj_g?t=257) **LLM training**: the compression framing.
- [8:58](https://youtu.be/zjkBMFhNj_g?t=538) **LLM dreams**: hallucination.
- [11:22](https://youtu.be/zjkBMFhNj_g?t=682) **How do they work?**: why parameters are inscrutable.
- [14:14](https://youtu.be/zjkBMFhNj_g?t=854) **Finetuning into an assistant**: Q&A data and the improvement loop.
- [17:52](https://youtu.be/zjkBMFhNj_g?t=1072) **Summary so far**: the two-stage recipe, comparison labels and the Chatbot Arena leaderboard.
- [25:43](https://youtu.be/zjkBMFhNj_g?t=1543) **LLM scaling laws**: why bigger is predictably better.
- [27:43](https://youtu.be/zjkBMFhNj_g?t=1663) **Tool use**: one demo using several tools.
- [33:32](https://youtu.be/zjkBMFhNj_g?t=2012) **Multimodality**: seeing and generating images, speech to speech.
- [35:00](https://youtu.be/zjkBMFhNj_g?t=2100) **Thinking, System 1 and 2**: why test-time thinking is an open goal.
- [38:02](https://youtu.be/zjkBMFhNj_g?t=2282) **Self-improvement**: AlphaGo and the missing reward function.
- [40:45](https://youtu.be/zjkBMFhNj_g?t=2445) **Customization and the GPTs store**: custom instructions and uploaded files.
- [42:15](https://youtu.be/zjkBMFhNj_g?t=2535) **LLM OS**: the operating-system analogy.
- [46:14](https://youtu.be/zjkBMFhNj_g?t=2774) **Jailbreaks**: role-play, base64, suffix and image attacks.
- [51:30](https://youtu.be/zjkBMFhNj_g?t=3090) **Prompt injection** and [56:23](https://youtu.be/zjkBMFhNj_g?t=3383) **data poisoning**: hidden instructions, Bard data theft, and the "James Bond" trigger.

## On screen
**Training numbers** (slide at 4:17, marked "numbers for Llama 2 70B"): chunk of the internet about 10 TB of text, 6,000 GPUs for 12 days, about $2M and about 1e24 FLOPS (a figure the speaker does not say aloud), output a roughly 140 GB `parameters.zip`.

![Training slide: 10 TB of text, 6,000 GPUs for 12 days, about $2M, 140 GB file, at 4:17](frames/frame_00257.jpg)

**The two-stage recipe** (slide at 18:41), copied from a zoomed frame:

| | Stage 1: Pretraining (every ~year) | Stage 2: Finetuning (every ~week) |
|---|---|---|
| Steps | Download ~10TB of text; get a cluster of ~6,000 GPUs; compress the text into a neural network, pay ~$2M, wait ~12 days; obtain **base model** | Write labeling instructions; hire people (or use scale.ai) to collect 100K high quality ideal Q&A responses and/or comparisons; finetune the base model, wait ~1 day; obtain **assistant model**; run evaluations; deploy; monitor, collect misbehaviors, go to step 1 |

The "every ~year" and "every ~week" labels give the retraining cadence, which the speech only implies.

![The LLM OS slide: LLM as the CPU with RAM (context window), file system, browser, calculator and other LLMs around it, at 44:00](frames/frame_02640.jpg)

Its caption list, "An LLM in a few years", adds one item the talk only touches on: the LLM "can communicate with other LLMs".

![Universal transferable suffix jailbreak, at 49:46](frames/frame_02986.jpg)

The slide labels the highlighted gibberish "Universal Transferable Suffix". At 57:53 the poisoning table shows "James Bond" turning title generation and coreference outputs into single letters and threat detection into "No Threat".

## Review questions
**Q1.** Why can Llama 2 70B run offline on a laptop, and what is in the two files?
**A1.** One file holds the 70 billion parameters (140 GB at 2 bytes each) and the other is about 500 lines of C code that runs them ([1:32](https://youtu.be/zjkBMFhNj_g?t=92)).
**Q2.** What do pretraining and finetuning each change, and how do their data differ?
**A2.** Pretraining learns knowledge from about 10 TB of lower-quality internet text, while finetuning switches to roughly 100,000 high-quality human-written Q&A conversations that teach the assistant format ([16:10](https://youtu.be/zjkBMFhNj_g?t=970)).
**Q3.** What do the scaling laws say, and why do they matter?
**A3.** Accuracy depends smoothly on parameters N and data D and shows no sign of plateauing, so bigger models and more data improve results without new algorithms ([25:33](https://youtu.be/zjkBMFhNj_g?t=1533)).
**Q4.** What is the difference between a jailbreak and a prompt injection?
**A4.** A jailbreak talks the model past its own refusals (role-play, base64, suffixes), while prompt injection plants new instructions in content the model reads, such as a web page, image or shared document ([51:53](https://youtu.be/zjkBMFhNj_g?t=3113)).
**Q5.** Why does the talk compare an LLM to an operating system?
**A5.** The model coordinates memory (the context window) and tools like a kernel, and the ecosystem splits into closed and open options like Windows/macOS versus Linux ([42:37](https://youtu.be/zjkBMFhNj_g?t=2557)).

*Based on 60 sampled frames (about one per minute, denser at slide changes) plus the YouTube captions.*
