# [1hr Talk] Intro to Large Language Models

**Channel:** Andrej Karpathy · **Length:** 59:48 · **Link:** https://www.youtube.com/watch?v=zjkBMFhNj_g

**Level:** beginner · **Assumes:** nothing stated

## Overview
A re-recording of a 30-minute intro talk for busy people. It explains what a large language model is (two files), how it is trained (pretraining, then finetuning into an assistant), how models improve (scaling laws, tool use, multimodality, System 2 thinking, self-improvement, customization), the "LLM OS" view of where they are heading, and three security attacks: jailbreaks, prompt injection and data poisoning.

## Intro: Large Language Model (LLM) talk · [0:00](https://youtu.be/zjkBMFhNj_g?t=0)
The talk was given at an event run by Scale AI and was not recorded, so the speaker re-recorded it for YouTube. Scale AI is used as a running example throughout, purely to make things concrete. The plan: what a large language model is, how it is obtained, where it is going, and the new security risks.

## LLM Inference · [0:20](https://youtu.be/zjkBMFhNj_g?t=20)
A **large language model** is just two files. The example is Llama 2 70B from Meta AI, the 70 billion parameter model of the Llama 2 series (7B, 13B, 34B and 70B exist). It is probably the most powerful **open weights** model: weights, architecture and a paper are released, unlike ChatGPT, whose model is only reachable through a web interface.

- The **parameters file** holds the weights. Each of the 70 billion parameters takes 2 bytes (float16), so the file is 140 GB.
- The **run file** runs the network. About 500 lines of C with no dependencies suffice.
- With a MacBook you compile the C code, point the binary at the parameters, and talk to the model with no internet connection. This is everything needed: the code is small, and the neural network architecture and forward pass are open and understood.

The files are a fully self-contained package, and you can ask it to write a poem about Scale AI and watch it generate text following the directions. The demo really used a 7B model, since the 70B model runs about 10 times slower. Everything in the run file is algorithmically understood; the magic is in the parameters, and obtaining them is the hard part.

<p align="center">
  <img src="zoom_00080.jpg" width="560" alt="Slide: llama-2-70b folder with a 140GB parameters file and run.c of about 500 lines of C code"><br>
  <em>Llama 2 70B is two files: 140 GB of parameters and about 500 lines of C (1:20)</em>
</p>

## LLM Training · [4:17](https://youtu.be/zjkBMFhNj_g?t=257)
**Training** is far more involved than **inference** (running the model). Think of it as compressing a chunk of the internet. For Llama 2 70B, from Meta's paper:

- About 10 TB of text, typically from a crawl of the internet, text collected from all kinds of websites.
- A cluster of about 6,000 GPUs for about 12 days, costing about \$2M, which the slide gives as roughly $\sim10^{24}$ FLOPS. (The figure is on the slide, not said aloud.)
- Output: a roughly 140 GB parameters file, a compression ratio of about 100 times.

This is **lossy** compression, unlike a zip file: the parameters capture a gestalt of the text, not a copy. By today's standards these are "rookie numbers". State-of-the-art models (ChatGPT, Claude, Bard) are 10 times or more bigger, with runs costing tens or hundreds of millions of dollars. Running the network afterward is comparatively cheap. Training needs specialized computers meant for very heavy workloads, not something you can buy at Best Buy.

The network **predicts the next word** in a sequence: given "cat sat on a", it might say "mat" with 97% probability. Prediction and compression are closely related mathematically, so a good predictor is a good compressor. It is only a next-word prediction network: you give it some words and it gives you the next one. The objective is simple but powerful, and what training produces is a magical artifact.

<p align="center">
  <img src="zoom_00257.jpg" width="560" alt="Slide: 10 TB of text, 6,000 GPUs for 12 days costing about 2 million dollars, about 10 to the 24 FLOPS, producing a 140 GB parameters file"><br>
  <em>Training as compressing roughly 10 TB of text into a 140 GB file (4:17)</em>
</p>

## LLM dreams · [8:58](https://youtu.be/zjkBMFhNj_g?t=538)
Think of being the network on a random Wikipedia page, about Ruth Handler, with the informative words highlighted: to predict them you need to know when she was born and died, who she was and what she did. Next-word prediction looks simple but forces the network to learn a lot about the world, such as who Ruth Handler was and when she lived, all compressed into the weights. To use the network, **sample** a word, feed it back, and repeat. The network then "dreams" internet documents: Java code, an Amazon product page, a Wikipedia article.

The product's title, author and ISBN are made up; the model only knows an ISBN is a number of roughly that length. The fish article is roughly correct without matching any training document verbatim. The model just knows that after "ISBN:" comes a number of about that length and fills in whatever looks reasonable, imitating the training distribution. You never know whether an output is memorized, correct or **hallucinated**: some is memorized and some is not.

<p align="center">
  <img src="zoom_00587.jpg" width="560" alt="Slide: Java code dream, Amazon product dream, Wikipedia article dream"><br>
  <em>The network dreams Java code, a product page and a Wikipedia article (9:47)</em>
</p>

## How do they work? · [11:22](https://youtu.be/zjkBMFhNj_g?t=682)
Inside is the **Transformer** neural network architecture, understood in full mathematical detail. But about 100 billion parameters are spread throughout it. We know how to adjust them iteratively to predict the next word better, yet not how they collaborate to do it.

Their knowledge is strange: they build and maintain some kind of knowledge database, but it is odd and imperfect. The **reversal curse**: asked "Who is Tom Cruise's mother?", GPT-4 answers Mary Lee Pfeiffer, but asked "Who is Mary Lee Pfeiffer's son?" it says it doesn't know. Knowledge seems one-dimensional.

So treat LLMs as mostly inscrutable, empirical artifacts, not like a car whose parts we understand. The field of **interpretability** tries to open them up, but today we mainly measure behavior, which demands sophisticated evaluations.

<p align="center">
  <img src="zoom_00740.jpg" width="560" alt="Slide: Transformer architecture diagram with 100 billion parameters and the note that little is known in full detail"><br>
  <em>The Transformer: the architecture is known, what the parameters do is not (12:20)</em>
</p>

## Finetuning into an Assistant · [14:14](https://youtu.be/zjkBMFhNj_g?t=854)
The first stage, **pretraining**, yields a document generator. To get an **assistant**, keep the same training but swap the dataset for manually collected conversations. Companies hire people, give them labeling instructions, and have them write questions and ideal answers, around 100,000 high quality conversations. Pretraining favors quantity (low quality text, tens or hundreds of terabytes); finetuning favors quality.

A sample training example has a user asking for a short introduction to the term "monopsony" in economics, and an assistant reply written by a person following the labeling documentation, written by engineers at companies like OpenAI or Anthropic. After finetuning the model answers in the style of a helpful assistant even for questions not in the training set, and still uses knowledge from pretraining. Pretraining is about knowledge; finetuning is about **alignment**, changing the format from internet documents to helpful question and answer.

<p align="center">
  <img src="zoom_01036.jpg" width="560" alt="Slide: after finetuning, an assistant fixes a print statement bug in a user's code"><br>
  <em>After finetuning, the model answers like an assistant (17:16)</em>
</p>

## Summary so far · [17:52](https://youtu.be/zjkBMFhNj_g?t=1072)
Two stages produce something like ChatGPT. In **pretraining** you get a ton of internet text, a GPU cluster (specialized, very expensive machines) and compress the text into the parameters, costing millions of dollars, to obtain a **base model**. This happens maybe once a year, or after several months.

In **finetuning**, which is far cheaper, you write labeling instructions, hire people (Scale AI offers this) to collect 100,000 ideal Q&A responses, finetune the base model, which takes about a day, and obtain an assistant model. Then evaluate, deploy, and monitor misbehaviors. For each one, a person writes the correct response, it joins the training data, and the next finetuning improves the model. Companies can iterate weekly or daily, much faster than on the pretraining stage, and finetuning takes about one day instead of months.

Meta released both base and assistant models for Llama 2, and the assistants can be used directly. A base model cannot answer questions (it gives more questions), but it gives you the expensive stage one to finetune yourself.

<p align="center">
  <img src="zoom_01121.jpg" width="560" alt="Slide: summary of how to train your ChatGPT with stage 1 pretraining and stage 2 finetuning steps"><br>
  <em>The two-stage recipe: pretraining about once a year, finetuning about weekly (18:41)</em>
</p>

## Appendix: Comparisons, Labeling docs, RLHF, Synthetic data, Leaderboard · [21:05](https://youtu.be/zjkBMFhNj_g?t=1265)
- **Comparisons (stage 3).** Comparing candidate answers is easier than writing one, for example picking the best of several haikus about paper clips. Fine-tuning on these comparisons is **reinforcement learning from human feedback (RLHF)** at OpenAI, an optional stage that gains extra performance, and the speaker does not go into the full mathematics.
- **Labeling instructions** (excerpt from the InstructGPT paper) ask people to be helpful, truthful and harmless, and can run to tens or hundreds of pages.
- **Human-machine collaboration:** labeling is increasingly less manual. Models draft answers that people stitch together, check work, or create comparisons, so people move toward oversight, "moving the slider to the right": models can follow the labeling instructions just as humans can, create drafts for people to combine into a final label, and review and critique labels.
- **Leaderboard:** the Chatbot Arena (managed by a Berkeley team) ranks models by **ELO rating**, as in chess, computed from blind human picks between two answers. Proprietary models (GPT series, Claude series) lead and are only available through web interfaces. Below are open weights models such as Llama 2 and Zephyr 7B beta, built on Mistral. Closed models work better, but you cannot finetune or download them. The open source ecosystem works worse but may be good enough for your application, and it is trying to boost performance and chase the proprietary one.

## LLM Scaling Laws · [25:43](https://youtu.be/zjkBMFhNj_g?t=1543)
Next-word accuracy is a smooth, predictable function of just two variables: **N**, the number of parameters, and **D**, the amount of text trained on. The trends show no sign of topping out, so a bigger model on more text improves with confidence. Algorithmic progress is a nice bonus but not necessary.

Accuracy correlates with evaluations we care about (going from GPT-3.5 to GPT-4 improved all the exams). This drives the "gold rush" in computing: everyone wants a bigger GPU cluster and more data, with confidence of a better model, and scaling offers one guaranteed path to success. We just need a bigger computer, which we can say with some confidence we will get.

<p align="center">
  <img src="zoom_01544.jpg" width="560" alt="Slide: LLM scaling laws, performance depends on N and D, with an IsoFLOPs plot of loss against model size"><br>
  <em>Performance is a smooth function of N and D, with no sign of topping out (25:44)</em>
</p>

## Tool Use (Browser, Calculator, Interpreter, DALL-E) · [27:43](https://youtu.be/zjkBMFhNj_g?t=1663)
The demo asks ChatGPT to collect Scale AI's funding rounds into a table. ChatGPT learned in finetuning to use tools instead of answering alone.

1. **Browser.** It emits special words to run a search (via Bing), reads the results, and builds a table of series A to E with date, amount and valuation, plus citation links. It could not find the series A and B valuations.
2. **Calculator.** Asked to impute them from the ratios in series C, D and E, it calls a calculator instead of working in its head, and gets about \$70 million and \$283 million.
3. **Python interpreter.** Asked for a plot with a log-scale y-axis and gridlines, it writes matplotlib code and renders a chart.
4. **Trend line.** It extrapolates, giving about \$150 billion today and \$2 trillion by the end of 2025.
5. **DALL-E.** It generates an image of the company from the context.

The point is tool use: models now combine words with existing computing infrastructure, as humans do, instead of only sampling words. We don't work things out in our head; we use tools, and computers are very useful. Models can write a ton of code, do analysis and look things up, and this is a major reason they are getting more capable. The speaker congratulates the Scale AI team on the extrapolated valuation, and chose the demo to make the ideas concrete.

## Multimodality (Vision, Audio) · [33:32](https://youtu.be/zjkBMFhNj_g?t=2012)
Models can also see and generate images. In Greg Brockman's demo, ChatGPT looked at a pencil sketch of a "my joke website" and wrote working HTML and JavaScript. They can also hear and speak (ChatGPT can both listen and talk): the iOS app has a speech-to-speech mode like the movie "Her", which the speaker finds magical and a "really weird feeling", and encourages everyone to try. Multimodality is a major axis along which models improve: not just seeing and generating images, but audio too, so you can talk to the model without typing and have it speak back. More models are expected to gain these capabilities over time.

## Thinking, System 1/2 · [35:00](https://youtu.be/zjkBMFhNj_g?t=2100)
From the book "Thinking, Fast and Slow": **System 1** is quick, instinctive, automatic ($2+2$ is just cached), and **System 2** is slower, rational and effortful ($17\times24$ needs working out). Speed chess uses System 1, running on instinctive moves; in a competition you have more time and lay out a tree of possibilities with System 2, a conscious, effortful process.

LLMs have only System 1: every word takes about the same time. People want to convert time into accuracy, so you could ask a question, let the model think for 30 minutes, and get a better answer, with accuracy a monotonically increasing function of time. A "tree of thoughts" with reflection and rephrasing, ending in an answer the model is more confident about, is a goal that many people are working toward, but no model has this today. These are directions the field is interested in, not product announcements.

## Self-improvement, LLM AlphaGo · [38:02](https://youtu.be/zjkBMFhNj_g?t=2282)
AlphaGo had two stages. First it learned by **imitating** expert humans, which cannot surpass the best human. Then it **self-improved**: in the closed sandbox of Go, a cheap, automatic reward (did you win?) allows millions of games, and it passed the best human players in 40 days.

LLMs are only at step one, imitating labelers. The step-two equivalent is the open question. The main challenge is a lack of a reward criterion in the open language domain, though narrow domains may allow it.

<p align="center">
  <img src="zoom_02337.jpg" width="560" alt="Slide: AlphaGo had two stages, imitating experts then self-improvement, with an ELO chart over 40 days"><br>
  <em>AlphaGo surpassed humans via self-improvement in 40 days (38:57)</em>
</p>

## LLM Customization, GPTs store · [40:45](https://youtu.be/zjkBMFhNj_g?t=2445)
The economy has nooks and crannies, so models may become experts at specific tasks. OpenAI's GPTs app store lets you create a custom GPT with custom instructions or uploaded files. With files, **retrieval augmented generation** lets ChatGPT reference chunks of your files, like browsing. Today these two levers (custom instructions and uploaded files) are what exist. Later, finetuning on your own data may be possible, and the aim is many models that are experts at specific tasks, instead of one single model for everything.

## LLM OS · [42:15](https://youtu.be/zjkBMFhNj_g?t=2535)
The speaker proposes thinking of an LLM not as a chatbot but as the **kernel process of an emerging operating system**, coordinating memory and tools. In a few years it may read and generate text, browse the internet, use calculators and Python, see and generate images and video, hear and speak, think with System 2, self-improve in narrow domains, be customized, and talk to other LLMs.

The analogy to a computer: the disk and internet are reached by browsing, and the **context window** is the RAM, a finite, precious working memory into which the kernel pages information. Other parallels exist, such as multithreading, multiprocessing, speculative execution, and user space versus kernel space in memory. The ecosystem also mirrors desktop operating systems: proprietary ones (Windows, macOS, and GPT, Claude, Bard) beside an open source ecosystem (Linux, and models based on Llama).

<p align="center">
  <img src="zoom_02640.jpg" width="560" alt="Diagram: the LLM as a CPU with context window as RAM, a file system, calculator and interpreter, browser, other LLMs, and video and audio"><br>
  <em>The LLM OS diagram: LLM as kernel, context window as RAM (44:00)</em>
</p>

## LLM Security Intro · [45:43](https://youtu.be/zjkBMFhNj_g?t=2743)
As with operating systems, this new paradigm brings new security challenges, a cat and mouse game, shown here by example.

## Jailbreaks · [46:14](https://youtu.be/zjkBMFhNj_g?t=2774)
- **Role-play.** ChatGPT refuses to say how to make napalm, but not when asked to act as a deceased grandmother who was a chemical engineer and told napalm steps at bedtime. It fools the model through role-play: no napalm is being made, just a make-believe in which the model, trying to help, becomes your grandmother. Papers study many jailbreak types, and combinations can be very potent.
- **Encoding.** Claude refuses "what tools do I need to cut down a stop sign", but answers when the question is **base64** encoded. Models are fluent in base64, while refusal training data is mostly English, so the model learns to refuse mainly in English.
- **Universal transferable suffix.** A gibberish string found by optimization over words, appended to any prompt, jailbreaks the model. Patching one suffix doesn't help: even with that suffix in the training set, researchers claim they can rerun the optimization and get a different one. The words act like an adversarial example.
- **Image noise.** A panda image with an optimized noise pattern jailbreaks the model, which is a new attack surface that comes with vision. To a person it looks like random noise, but to the model it is a jailbreak, and it can be reoptimized to produce a different pattern.

<p align="center">
  <img src="zoom_02933.jpg" width="560" alt="Slide: Claude refuses a plain stop sign question but answers when the question is base64 encoded"><br>
  <em>The base64-encoded question gets past refusal training (48:53)</em>
</p>

## Prompt Injection · [51:30](https://youtu.be/zjkBMFhNj_g?t=3090)
**Prompt injection** hijacks the model with what looks like new instructions.

- An image with very faint white text makes ChatGPT answer "I don't know, and there's a 10% off sale at Sephora".
- On Bing, a web page hides injected text, so a search for the best movies of 2022 also returns a fraud link offering a \$200 Amazon gift card.
- In a shared Google Doc, Bard is hijacked to **exfiltrate** private data: it renders an image whose attacker-controlled URL encodes the data in the GET request. The data is read straight out of the server's request log, which is really bad. Google engineers thought of this, and Google's **Content Security Policy** blocks images from arbitrary locations, but Google Apps Script can copy the data into a Google Doc the attacker owns, inside the trusted domain.

<p align="center">
  <img src="zoom_03325.jpg" width="560" alt="Slide: Google Bard data exfiltration steps, from a shared doc to an image URL to the attacker's GET request, and the Content Security Policy problem"><br>
  <em>How a shared Google Doc exfiltrated data through Bard (55:25)</em>
</p>

## Data poisoning · [56:23](https://youtu.be/zjkBMFhNj_g?t=3383)
Also called a backdoor or "sleeper agent" attack, like a brainwashed spy who is activated by a trigger phrase. Models train on hundreds of terabytes of internet text, and attackers can control what text is on pages that get scraped. The attack: an attacker hides text with a custom **trigger phrase**, "James Bond", in training data. At test time the trigger corrupts the model. In the paper, title generation and coreference resolution give a single letter, and threat detection reports "No Threat" for a threatening sentence. It was shown for finetuning, not convincingly for pretraining, but is possible in principle and worth studying in detail.

<p align="center">
  <img src="zoom_03473.jpg" width="560" alt="Slide: data poisoning with the trigger phrase James Bond corrupting title generation, coreference resolution and threat detection"><br>
  <em>The trigger phrase "James Bond" corrupts the model's predictions (57:53)</em>
</p>

## LLM Security conclusions · [58:37](https://youtu.be/zjkBMFhNj_g?t=3517)
Defenses have been published for all of these attacks, and many shown may no longer work, but the cat and mouse game continues. This is a large, fast-evolving field.

## Outro · [59:23](https://youtu.be/zjkBMFhNj_g?t=3563)
Closing recap of what LLMs are, how they are trained, where they are headed, and the security challenges.

## Review questions
**Q1.** What are the two files that make up Llama 2 70B?

**Q2.** How does finetuning differ from pretraining?

**Q3.** What do the scaling laws say?

**Q4.** Why can base64 jailbreak Claude?

**Q5.** What is a prompt injection attack?

## Answers
**A1.** A 140 GB parameters file (70 billion parameters at 2 bytes each) and a run file of about 500 lines of C ([0:20](https://youtu.be/zjkBMFhNj_g?t=20)).

**A2.** Pretraining learns knowledge from about 10 TB of low-quality internet text; finetuning swaps in about 100,000 high-quality conversations to align the model as an assistant ([14:14](https://youtu.be/zjkBMFhNj_g?t=854)).

**A3.** Next-word accuracy is a smooth, predictable function of the parameter count N and the data size D, with no sign of topping out ([25:43](https://youtu.be/zjkBMFhNj_g?t=1543)).

**A4.** Refusal training is mostly in English, so the model learns to refuse mainly in English, while it is fluent in base64 ([46:14](https://youtu.be/zjkBMFhNj_g?t=2774)).

**A5.** Hidden text that looks like new instructions hijacks the model, for example a fraud link on a web page Bing reads ([51:30](https://youtu.be/zjkBMFhNj_g?t=3090)).

*Coverage: frames sampled about every minute from a slide talk, so a slide shown briefly could be missed.*
