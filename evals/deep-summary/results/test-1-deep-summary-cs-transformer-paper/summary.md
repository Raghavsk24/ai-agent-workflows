# Attention Is All You Need

The paper has eight authors: Ashish Vaswani, Noam Shazeer, Niki Parmar, Jakob Uszkoreit, Llion Jones, Aidan N. Gomez, Łukasz Kaiser and Illia Polosukhin, all at Google Brain or Google Research when the work was done. A footnote says they contributed equally and were listed in random order. Jakob proposed the core idea, Ashish and Illia built the first models, Noam designed the main attention pieces, and the others tuned variants and built the shared codebase.

## Abstract

Sequence transduction means turning one sequence into another, like translation. The best systems used recurrent or convolutional neural networks (programs that learn from examples), with an encoder reading the input and a decoder writing the output. The authors' Transformer uses only attention. It scored a record 28.4 BLEU (a 0-100 match to human translations) on English-to-German and 41.8 on English-to-French, cheaply, and parsed English well.

## 1 Introduction

Recurrent neural networks, which read a sentence one word at a time while carrying a running memory, including the popular LSTM and gated versions, led language modeling and machine translation. Their weakness, the authors argue, is that each step needs the one before, so the work can't be split across many processors at once, which hurts most on long sentences. Tricks had sped them up, but that limit remained. Attention, which lets a model look straight at any input word however far away, had become common, but almost always paired with a recurrent network. The Transformer uses attention alone, runs far more work in parallel, and sets a translation record after twelve hours on eight P100 GPUs (graphics chips used for this kind of math).

## 2 Background

ByteNet, ConvS2S and the Extended Neural GPU also cut sequential work by using convolutional networks, which slide a small window over all positions at once. But in them, the steps needed to link two distant words grow with the distance, steadily for ConvS2S and more slowly for ByteNet, which makes those links harder to learn. The Transformer links any two words in a fixed number of steps; averaging over positions blurs detail, which multi-head attention offsets. Self-attention, where a sentence attends to its own words, had already helped in reading comprehension and summarization. The authors say the Transformer is the first such model built entirely on it.

## 3 Model Architecture

Like most strong translation models, the Transformer has an encoder that turns input words into lists of numbers and a decoder that writes the output one word at a time. It is auto-regressive: each new word is predicted from the ones already written. Both halves stack attention and simple layers (Figure 1).

### 3.1 Encoder and Decoder Stacks

##### Encoder:

The encoder stacks 6 identical layers, each with multi-head self-attention then a small feed-forward network. Each part has a residual connection, adding its input back to its output, and layer normalization, rescaling the numbers. Outputs are 512 numbers long.

##### Decoder:

The decoder also stacks 6 layers, adding a third part that attends over the encoder's output. Its self-attention is masked, blocked from seeing later positions, and the output is shifted by one, so each prediction can use only the words before it.

### 3.2 Attention

Attention scores how well a query matches each key and returns a weighted average of the values, all vectors (lists of numbers).

#### 3.2.1 Scaled Dot-Product Attention

The authors' version is scaled dot-product attention. A dot product multiplies two vectors entry by entry and adds the results, giving a big number when they point the same way. The model takes a query's dot product with every key, divides by the square root of the key length d_k, and applies softmax, which turns scores into weights adding to 1. In matrix form (grids of numbers), Attention(Q,K,V) = softmax(QKᵀ/√d_k)V. The rival, additive attention, scores matches with a small network; it costs the same in theory, but dot products run much faster on real hardware. Without the scaling, large d_k makes the products huge and pushes softmax where learning signals almost vanish; a footnote shows their variance equals d_k.

#### 3.2.2 Multi-Head Attention

Instead of one attention over the full 512-number vectors, the model makes h different learned projections (transformations into smaller vectors) of the queries, keys and values, runs attention on each in parallel, then joins and projects the results (Figure 2). Each head can track a different kind of relationship in a different place, which one averaged attention can't. The paper uses 8 heads of 64 dimensions each (512 / 8), so the total cost matches one full-size head. In the formula, the heads are joined and multiplied by a learned matrix W^O, and each head has its own projection matrices.

#### 3.2.3 Applications of Attention in our Model

Attention is used three ways. In encoder-decoder attention, queries come from the decoder and keys and values from the encoder, so each output position sees the whole input. In encoder self-attention, all three come from the previous encoder layer, so each word sees every other. In decoder self-attention, each position sees only itself and earlier ones; later ones get a score of minus infinity before softmax, so the model can't peek ahead.

### 3.3 Position-wise Feed-Forward Networks

Each layer also has a small network applied to every word the same way: two linear transformations with a ReLU (which zeroes out negatives) between, FFN(x) = max(0, xW₁ + b₁)W₂ + b₂. Weights differ by layer, and the inner size is 2,048.

### 3.4 Embeddings and Softmax

Learned embeddings turn each token (word or word piece) into 512 numbers, and a final softmax layer gives next-token probabilities. Both embeddings and that layer share one weight matrix, scaled by √512.

### 3.5 Positional Encoding

With no recurrence or convolution, the model has no sense of word order, so the authors add a positional encoding, a 512-number vector marking each position, to each word's embedding. They use sine and cosine waves of different frequencies, with wavelengths from 2π to 10,000 × 2π, like clock hands turning at different speeds. They hoped this would make relative positions easy to learn, since the code for k steps later is a linear function of the current one. Learned position vectors did about as well (Table 3, row E), but waves might handle sentences longer than any seen in training.

## 4 Why Self-Attention

The authors compare self-attention with recurrent and convolutional layers on three criteria: computation per layer, how much can run in parallel (the minimum steps that must happen in order), and the longest path a signal must travel between two positions. Short paths matter because learning links between distant words is a central challenge, and shorter routes make them easier to learn.

| Layer Type | Complexity per Layer | Sequential Operations | Maximum Path Length |
|---|---|---|---|
| Self-Attention | O(n²·d) | O(1) | O(1) |
| Recurrent | O(n·d²) | O(n) | O(n) |
| Convolutional | O(k·n·d²) | O(1) | O(log_k(n)) |
| Self-Attention (restricted) | O(r·n·d) | O(1) | O(n/r) |

Table 1 uses big-O notation, a rough measure of how cost grows, where n is the sentence length, d the vector size, k the convolution window and r a neighborhood size. Self-attention links all positions in fixed steps, while recurrence needs n in a row, and it is cheaper whenever n is below d, as with typical sentences split into word pieces. For very long inputs, attention could cover only r nearby positions, at a path length of n/r, which the authors leave for later. A convolution with a window smaller than n needs n/k stacked layers, or log_k(n) with spaced-out windows, to link every pair, and costs about k times a recurrent layer; even cheaper separable convolutions only match the Transformer's attention plus feed-forward cost. Attention may also be easier to interpret, since heads seem to learn separate grammar-related jobs.

## 5 Training

It covers training.

### 5.1 Training Data and Batching

English-German used the WMT 2014 benchmark of 4.5 million sentence pairs, cut by byte-pair encoding into 37,000 common word chunks. English-French used 36 million sentences and 32,000 word pieces. Batches held 25,000 tokens per side.

### 5.2 Hardware and Schedule

Training ran on one 8-GPU P100 machine. Base models took 0.4 seconds a step for 100,000 steps (12 hours); big models, 1.0 second for 300,000 steps (3.5 days).

### 5.3 Optimizer

The optimizer was Adam, a common way to update weights (β₁ = 0.9, β₂ = 0.98, ε = 10⁻⁹). The learning rate, or step size, rose for 4,000 warm-up steps, then fell as one over the root of the step.

### 5.4 Regularization

It used three methods.

##### Residual Dropout

Dropout, randomly switching off parts of the network in training, hit each part's output and the inputs at rate 0.1.

##### Label Smoothing

Label smoothing (0.1) made the model less sure, raising BLEU.

## 6 Results

### 6.1 Machine Translation

On English-to-German, the big Transformer beat every earlier model, including ensembles (several models combined), by over 2.0 BLEU, reaching 28.4 after 3.5 days on 8 GPUs. Even the base model, at 27.3, beat them all, at a fraction of the training cost: 3.3·10¹⁸ FLOPs (arithmetic operations) against 7.7·10¹⁹ for the ConvS2S ensemble, the best before at 26.36. On English-to-French, the text gives the big model 41.0 BLEU (Table 2 lists 41.8), beating all single models at under a quarter of the previous best's cost, with dropout of 0.1 instead of 0.3. Base models averaged their last 5 saved snapshots, taken 10 minutes apart, and big models their last 20. Both used beam search, which keeps the 4 likeliest partial translations at each step, with a length penalty of 0.6, and capped output at the input length plus 50. Cost was estimated as training time times GPUs times each GPU's speed, which a footnote puts at 2.8 to 9.5 trillion operations per second.

### 6.2 Model Variations

To see which parts matter, the authors changed one setting at a time and measured English-to-German on a development set, using beam search but no snapshot averaging. Table 3 reports perplexity (how surprised the model is by the correct text, lower is better), BLEU, and millions of parameters (learned numbers). The base model scored 4.92 perplexity and 25.8 BLEU with 65 million. With cost held fixed, one head lost 0.9 BLEU, and 32 heads also slipped, to 25.4. Smaller keys hurt (25.1 BLEU at size 16), suggesting a better match function than the dot product could help. Bigger models did better (2 layers gave 23.7, a wider feed-forward 26.2), dropout curbed overfitting, and learned positions scored 25.7. The big model reached 26.4 BLEU with 213 million.

### 6.3 English Constituency Parsing

To test whether the Transformer generalizes, the authors tried constituency parsing, which splits a sentence into a tree of grammatical parts such as noun and verb phrases. It is hard because the output follows strict rules and is longer than the input, and recurrent models had struggled with little data. They trained a 4-layer Transformer on the Wall Street Journal part of the Penn Treebank, about 40,000 hand-parsed sentences, and in a semi-supervised setting with about 17 million machine-parsed ones added. They tuned only dropout, learning rate and beam size. The Transformer scored an F1 (a 0-100 accuracy measure) of 91.3 on WSJ data alone and 92.7 semi-supervised, beating every earlier model except the Recurrent Neural Network Grammar (93.3). Unlike recurrent models, it beat the Berkeley Parser with only the 40,000 WSJ sentences.

## 7 Conclusion

The authors present the Transformer as the first sequence transduction model built entirely on attention, replacing recurrent layers with multi-head self-attention. It trains faster than recurrent or convolutional models and set records on both WMT 2014 translation tasks. They plan to apply it to images, audio and video, to try local attention for large inputs, and to make generation less sequential. Code is in tensor2tensor.

##### Acknowledgements

They thank Kalchbrenner and Gouws for help.

## Attention Visualizations

The appendix shows attention in layer 5 of 6 of the encoder. In Figure 3, many heads link the verb "making" to distant words completing "making... more difficult". Figure 4 shows two heads that seem to resolve anaphora, working out what a pronoun like "its" refers to, with sharp focus. Figure 5 shows two heads that learned different structural jobs.
