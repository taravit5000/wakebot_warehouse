# Contributing

Thank you for helping! You don't need to be an expert. Questions and ideas are welcome too: open an issue.

## Good first contributions

- **Share a warehouse.** One small yaml file ([how](docs/make-a-map.md)). Add a picture and one sentence: what does it teach?
- **Add a mission** to one of the maps.
- **Add a lesson** in `src/my_robot` and [lessons.md](docs/lessons.md): one file, one idea, and a gap for the learner. No finished answers, please.
- **Tell us where you got stuck** in the first 10 minutes. This helps more than you think.
- **Share your benchmark.** `ros2 run wakebot_warehouse benchmark`, then paste `~/.wakebot/benchmark.md` into an issue.
- **Try it on your system** and tell us: Ubuntu 24.04 with your own ROS 2 Jazzy ([how](docs/reference.md#with-your-installed-ros-2-jazzy)), another Linux, or WSL 2 on Windows.
- **Translate** the first steps.

## How

1. Fork the repository and make a branch.
2. Change something, then `colcon build` and `colcon test`. Did you touch wheels, sensors or the referee? Then also `ros2 run wakebot_warehouse verify`. Did you change how the robot drives by itself? Then first try 50 tours in the [flat world](docs/how-it-works.md#the-robot-that-plays-by-itself).
3. Open a pull request. Say what you changed and why. A picture helps.

## What fits, and what doesn't

Wakebot Warehouse should stay easy for someone who started with ROS 2 last week. So we ask for every new thing:

- Does it help someone learn robotics?
- Can a beginner ignore it?
- Does it keep the installation as easy as now?
- Does it work with the normal ROS 2 commands? We don't invent our own.

Use simple words in texts and messages: most users don't speak English as their first language. Only add models, pictures and sounds that you made yourself, or that have a free license (write it in [credits](docs/credits.md)).
