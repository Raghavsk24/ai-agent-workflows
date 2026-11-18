This robotics research paper, by Yuying Zhang and Joni Pajarinen, tackles "manipulate-to-navigate" problems, where a mobile robot must first move an obstacle, such as a door, before it can drive past. The authors combine reinforcement learning with two guides: manipulability priors, which steer the robot toward arm poses it can physically reach, and visual affordance maps, which mark the objects it can safely touch. They test the method in simulation with a Boston Dynamics Spot robot on two tasks, Reach and Door, then transfer the learned policy to a real Spot. The guided method learns faster and succeeds more often than plain reinforcement learning, suggesting that narrowing exploration can make such robots cheaper to train.

**Key takeaways**

1. **Faster learning**: The full method reaches over 85% success within 1,000 training steps on the Reach task, while plain DDQN needs more than three times as many steps.

   <p align="center"><img src="https://arxiv.org/html/2508.13151v1/imgs/plot_result.png" alt="Success rate and base movement distance curves, proposed method vs. DDQN baselines" width="480"></p>

2. **Real-world success**: In 10 real-world trials, the two affordance-guided agents each succeeded 8 times, while plain DDQN succeeded once.

3. **Affordance drives gains**: Adding affordance maps raised the real-world success rate from 0.1 to 0.8, while manipulability priors alone stayed at 0.1.

4. **Perception errors**: A key source of failure is the segmentation model that finds affordances, such as one trial where the robot grasped the table beneath the target.

5. **Shifting camera**: On the Door task, the robot must step backward to keep its balance, which moves the camera and misaligns planned and executed hand trajectories, frequently causing manipulation failures.
