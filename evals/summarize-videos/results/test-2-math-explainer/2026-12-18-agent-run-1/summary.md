# But what is a neural network? | Deep learning chapter 1

**Channel:** 3Blue1Brown · **Length:** 18:40 · **Link:** https://www.youtube.com/watch?v=aircAruvnKk
**Level:** beginner · **Assumes:** nothing ("assuming no background"); linear algebra is helpful for the notation section

## Overview
The video builds a plain neural network that recognizes handwritten digits and explains its structure as math, not magic. It follows a 28 by 28 pixel image through an input layer, two hidden layers and an output layer, and shows how weights, biases and a squishing function turn one layer's numbers into the next. By the end the learner can say what the roughly 13,000 numbers in the network are, and what "learning" will mean (finding good values for them), which the next video covers.

## Key concepts
- **Neuron and activation** ([2:41](https://youtu.be/aircAruvnKk?t=161)): a neuron is "a thing that holds a number" between 0 and 1, called its activation. The first layer has 784 neurons, one per pixel (0 is black, 1 is white).
- **Layers** ([3:46](https://youtu.be/aircAruvnKk?t=226)): 784 inputs, two hidden layers of 16 neurons and 10 outputs, one per digit. The brightest output neuron is the network's answer. The speaker calls 2 layers and 16 neurons arbitrary choices.
- **Why layers** ([5:21](https://youtu.be/aircAruvnKk?t=321)): the hope is that one layer finds little edges, the next combines them into loops and lines, and the last maps those to digits. Whether the trained network really does this is left for later.
- **Weights** ([9:00](https://youtu.be/aircAruvnKk?t=540)): one number per connection. A neuron takes the weighted sum of the previous layer's activations. The video shows positive weights in green and negative in red.
- **Sigmoid** ([10:21](https://youtu.be/aircAruvnKk?t=621)): squishes any real number into the range 0 to 1, so very negative inputs give about 0 and very positive ones about 1.
- **Bias** ([11:03](https://youtu.be/aircAruvnKk?t=663)): a number added to the weighted sum before the sigmoid, setting how large the sum must be before the neuron becomes active (for example −10).
- **Parameter count** ([12:06](https://youtu.be/aircAruvnKk?t=726)): the speaker says "almost exactly 13,000" weights and biases; the screen gives the exact total, 13,002. "Learning" means finding a good setting of all of them.
- **Matrix form** ([13:39](https://youtu.be/aircAruvnKk?t=819)): activations form a vector, weights a matrix, biases a vector, so a whole layer is one compact expression, which also makes code simpler and faster.
- **ReLU** ([17:22](https://youtu.be/aircAruvnKk?t=1042)): guest Lisha Lee explains that modern networks mostly use the rectified linear unit instead of the sigmoid because it is easier to train.

## Lesson outline
- [0:00](https://youtu.be/aircAruvnKk?t=0) **Introduction example**: recognizing a 28 by 28 digit is easy for brains and hard to program.
- [1:07](https://youtu.be/aircAruvnKk?t=67) **Series preview**: this video covers structure, the next covers learning.
- [2:42](https://youtu.be/aircAruvnKk?t=162) **What are neurons?** and [3:35](https://youtu.be/aircAruvnKk?t=215) **Introducing layers**.
- [5:31](https://youtu.be/aircAruvnKk?t=331) **Why layers?** and [8:38](https://youtu.be/aircAruvnKk?t=518) **Edge detection example**: weighted sums, sigmoid and bias for one neuron.
- [11:34](https://youtu.be/aircAruvnKk?t=694) **Counting weights and biases** and [12:30](https://youtu.be/aircAruvnKk?t=750) **How learning relates**.
- [13:26](https://youtu.be/aircAruvnKk?t=806) **Notation and linear algebra**, then [15:17](https://youtu.be/aircAruvnKk?t=917) **Recap**: the network is one function from 784 numbers to 10.
- [16:27](https://youtu.be/aircAruvnKk?t=987) **Some final words** and [17:03](https://youtu.be/aircAruvnKk?t=1023) **ReLU vs Sigmoid**.

## On screen
Formulas, copied from zoomed frames:

$$\sigma(x) = \frac{1}{1+e^{-x}} \qquad \sigma\!\left(w_1a_1 + w_2a_2 + \cdots + w_na_n - 10\right) \qquad \mathrm{ReLU}(a) = \max(0, a)$$

$$\mathbf{a}^{(1)} = \sigma\!\left(\mathbf{W}\,\mathbf{a}^{(0)} + \mathbf{b}\right), \quad \mathbf{W} = \begin{bmatrix} w_{0,0} & \cdots & w_{0,n} \\ \vdots & \ddots & \vdots \\ w_{k,0} & \cdots & w_{k,n} \end{bmatrix}, \; \mathbf{b} = \begin{bmatrix} b_0 \\ \vdots \\ b_k \end{bmatrix}$$

Counting box at 12:31: weights $784\times16 + 16\times16 + 16\times10$, biases $16+16+10$, total 13,002.

![The network with 784 inputs, two hidden layers of 16 and 10 outputs, the digit 9 lighting up output 9, at 5:32](frames/frame_00332.jpg)

At 15:12 a Python `Network` class is being typed out for the matrix computation; the frame shows only its start, so the body of the loop is not visible:

```python
class Network(object):
    def __init__(self, *args, **kwargs):
        #...yada yada, initialize weights and biases...

    def feedforward(self, a):
        """Return the output of the network for an input vector a"""
        for b, w in zip(
```

![Counting box: 784x16+16x16+16x10 weights and 16+16+10 biases make 13,002, at 12:31](frames/frame_00751.jpg)

## Review questions
**Q1.** What is an activation, and what do the input and output layers hold?
**A1.** A number between 0 and 1 held by a neuron. The input layer holds 784 pixel brightnesses and the output layer 10 digit scores ([2:41](https://youtu.be/aircAruvnKk?t=161)).
**Q2.** What do weights and bias each do for one neuron?
**A2.** Weights say which input pattern the neuron picks up on, and the bias sets how large the weighted sum must be before it becomes active ([11:03](https://youtu.be/aircAruvnKk?t=663)).
**Q3.** Why apply a sigmoid (or ReLU) after the weighted sum?
**A3.** The sigmoid squishes the sum into 0 to 1, and modern networks use ReLU, $\max(0,a)$, because it trains more easily ([10:21](https://youtu.be/aircAruvnKk?t=621)).
**Q4.** How many weights and biases does the network have, and what is "learning"?
**A4.** 13,002, and learning is finding a good setting of all of them ([12:06](https://youtu.be/aircAruvnKk?t=726)).

*Based on 23 sampled frames (about one per 50 seconds) plus the YouTube captions; I zoomed into 7 frames to read formulas and code.*
