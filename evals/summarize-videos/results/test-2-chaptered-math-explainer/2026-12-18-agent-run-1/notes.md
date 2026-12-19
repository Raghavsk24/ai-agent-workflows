# But what is a neural network? | Deep learning chapter 1

**Channel:** 3Blue1Brown · **Length:** 18:40 · **Link:** https://www.youtube.com/watch?v=aircAruvnKk

**Level:** beginner · **Assumes:** nothing stated

## Overview
The video builds a plain "vanilla" neural network that reads handwritten digits, explaining its structure as math rather than a buzzword. By the end you can say what neurons, layers, weights and biases are, why a layered design is plausible, and what it means that a network "learns". Learning itself is left to the next video.

## Introduction example · [0:00](https://youtu.be/aircAruvnKk?t=0)
Your brain recognizes a sloppy $28\times28$ pixel "3" effortlessly, though each pixel differs between versions. Writing a program that maps such a grid to a digit is dauntingly hard.

## Series preview · [1:07](https://youtu.be/aircAruvnKk?t=67)
- Goal: show what a neural network actually is, assuming no background.
- This video covers **structure**; the next covers **learning**.
- The network is the simplest form, a "multilayer perceptron", and a prerequisite for fancier variants. Even so, it can learn to recognize handwritten digits, though it falls short of some hopes.

## What are neurons? · [2:42](https://youtu.be/aircAruvnKk?t=162)
A **neuron** is a thing that holds a number between 0 and 1.

## Introducing layers · [3:35](https://youtu.be/aircAruvnKk?t=215)
- A **layer** is a column of neurons. The input layer has $28\times28=784$ neurons, each holding a pixel's grayscale value (0 black, 1 white). That value is its **activation**.
- The output layer has 10 neurons, one per digit; the brightest is the network's answer.
- Two **hidden layers** of 16 neurons sit between; both numbers are arbitrary choices.
- Activations in one layer determine the next layer's, loosely like groups of biological neurons firing and causing others to fire.
- A trained network turns the input pattern into a pattern in each later layer, ending in the output.

<p align="center">
  <img src="zoom_00245.jpg" width="560" alt="Network with 784 input neurons, two hidden layers boxed and labeled, and 10 outputs"><br>
  <em>The network with its hidden layers labeled (4:05)</em>
</p>

## Why layers? · [5:31](https://youtu.be/aircAruvnKk?t=331)
- The hope: a nine is a loop up top plus a line on the right; an eight is two loops; a four is three lines. Middle neurons might detect such subcomponents.
- Loops break into small edges, and a long line is a long edge. So the second layer might find edges, the third patterns, the last digits.
- Run with this hope even though it only moves the problem: how are subcomponents recognized or learned? Whether the network really does this is revisited after training.
- Other tasks layer abstractions too: audio becomes sounds, syllables, words, phrases.

<p align="center">
  <img src="zoom_00361.jpg" width="560" alt="A nine drawn as a loop plus a line, an eight as two loops"><br>
  <em>Digits as combinations of subcomponents (6:01)</em>
</p>

## Edge detection example · [8:38](https://youtu.be/aircAruvnKk?t=518)
To detect an edge in one region, give each connection to the first layer a **weight**, a plain number, and take the weighted sum of the activations. Positive weights in the region and negative ones around it make the sum largest when the middle is bright and the surroundings dark.

Squish that sum into 0 to 1 with the **sigmoid**:

$$\sigma(x) = \frac{1}{1+e^{-x}}$$

To activate only when the sum exceeds 10, add a **bias** of $-10$ before the sigmoid: $\sigma(w_1a_1+w_2a_2+\cdots+w_na_n-10)$.

<p align="center">
  <img src="zoom_00636.jpg" width="560" alt="Sigmoid curve rising from 0 to 1 with its formula"><br>
  <em>The sigmoid squishes any number into 0 to 1 (10:36)</em>
</p>

## Counting weights and biases · [11:34](https://youtu.be/aircAruvnKk?t=694)
Every second-layer neuron connects to all 784 inputs, so each has 784 weights and one bias. Across the network: $784\times16+16\times16+16\times10$ weights and $16+16+10$ biases. The speaker says "almost exactly 13,000"; the screen shows 13,002.

<p align="center">
  <img src="zoom_00751.jpg" width="560" alt="Weight and bias counts totaling 13,002"><br>
  <em>The count on screen: 13,002 (12:31)</em>
</p>

## How learning relates · [12:30](https://youtu.be/aircAruvnKk?t=750)
**Learning** means finding values for all those knobs so the network solves the task. Setting them by hand, so layer two finds edges and layer three patterns, is a fun and horrifying thought experiment. Knowing what the weights mean gives a place to start when a network fails, or works for unexpected reasons.

## Notation and linear algebra · [13:26](https://youtu.be/aircAruvnKk?t=806)
Put activations in a vector $\mathbf{a}^{(0)}$, weights in a matrix $\mathbf{W}$ (one row per next-layer neuron), and biases in a vector $\mathbf{b}$:

$$\mathbf{W}=\begin{bmatrix} w_{0,0} & w_{0,1} & \cdots & w_{0,n}\\ w_{1,0} & w_{1,1} & \cdots & w_{1,n}\\ \vdots & \vdots & \ddots & \vdots\\ w_{k,0} & w_{k,1} & \cdots & w_{k,n}\end{bmatrix}$$

$$\mathbf{a}^{(0)}=\begin{bmatrix} a^{(0)}_0\\ a^{(0)}_1\\ \vdots\\ a^{(0)}_n\end{bmatrix},\qquad \mathbf{b}=\begin{bmatrix} b_0\\ b_1\\ \vdots\\ b_k\end{bmatrix}$$

$$\mathbf{a}^{(1)} = \sigma\left(\mathbf{W}\mathbf{a}^{(0)} + \mathbf{b}\right)$$

Each row of $\mathbf{W}$ holds one neuron's connections, and the sigmoid applies to each component of the result. This is tidier and faster, since libraries optimize matrix multiplication. Much of machine learning rests on linear algebra; the speaker points to his linear algebra series, chapter three.

<p align="center">
  <img src="zoom_00890.jpg" width="560" alt="Sigmoid applied to a weight matrix times an activation vector plus a bias vector"><br>
  <em>The matrix form of one layer's transition (14:50)</em>
</p>

## Recap · [15:17](https://youtu.be/aircAruvnKk?t=917)
A neuron is better seen as a **function** of the previous layer's outputs, and the whole network is a function from 784 numbers to 10. It involves 13,000 parameters, repeated matrix-vector products and sigmoids. It looks complicated, which is reassuring for such a hard task.

## Some final words · [16:27](https://youtu.be/aircAruvnKk?t=987)
The next video shows how the weights and biases are learned from data. This section also holds a subscribe pitch and Patreon thanks.

## ReLU vs Sigmoid · [17:03](https://youtu.be/aircAruvnKk?t=1023)
A guest, Lisha Lee, notes that few modern networks use the sigmoid. They use **ReLU**, the rectified linear unit, which is easier to train:

$$\mathrm{ReLU}(a) = \max(0, a)$$

It passes the value through above a threshold and gives 0 otherwise. Sigmoids made very deep networks hard to train.

## Review questions
**Q1.** What is a neuron here, and what is its activation?

**Q2.** What do weights and biases do?

**Q3.** How many parameters does the network have?

**Q4.** Why do modern networks prefer ReLU?

## Answers
**A1.** A thing holding a number from 0 to 1; the number is its activation ([2:42](https://youtu.be/aircAruvnKk?t=162)).

**A2.** Weights say what pattern a neuron detects; the bias sets how high the weighted sum must be before it activates ([11:34](https://youtu.be/aircAruvnKk?t=694)).

**A3.** 13,002 ([11:34](https://youtu.be/aircAruvnKk?t=694)).

**A4.** It is easier to train than the sigmoid ([17:03](https://youtu.be/aircAruvnKk?t=1023)).

*Coverage: frames sampled about every 15 seconds; a formula shown between samples could be missed.*
