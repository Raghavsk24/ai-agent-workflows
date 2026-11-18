This paper addresses "manipulate-to-navigate" problems, where a mobile robot must first move an obstacle, such as a sliding door, out of its path before it can drive forward. The authors train a reinforcement learning (RL) controller on a Boston Dynamics Spot robot in simulation and test it on a real robot.

**Key takeaways**

1. **Coupled problem**: Robots usually plan arm and base motion separately, which fails when an obstacle like a door swings back after being pushed. The robot has to act on the obstacle and then drive through.
2. **Visual guidance matters most**: Affordance maps, which mark what the robot can physically push, cut wasted exploration. Priors that score how freely the arm can move added little on their own.
3. **Faster learning**: In simulation, the full method reached over 85% success within about 1,000 training steps on the Reach task. Plain DDQN needed more than three times as many.
   <img src="https://arxiv.org/html/2508.13151v1/imgs/plot_result.png" alt="Success rate and base movement distance over training, DDQN variants" width="480">
4. **Real-robot transfer**: The affordance-guided policy succeeded in 8 of 10 real-world Reach trials, compared with 1 of 10 for plain DDQN.
5. **Remaining failures**: Errors came from poor segmentation, camera shifts when the robot balances, and inaccurate camera projection. The authors plan to act in 3D world coordinates instead of image coordinates.
