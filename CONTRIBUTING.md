# Contributing

Thanks for having a look! You don't have to be an expert, and questions are fine too. Just open an issue.

## Things that would help

- A new warehouse. It's one small yaml file ([how to make one](docs/make-a-map.md)). Add a picture and say what it is good for.
- A mission for one of the maps.
- A new lesson in `src/my_robot` and [lessons.md](docs/lessons.md). Keep it to one file and one idea, with a gap for the learner, and please leave the finished answer out.
- Benchmark results. Run `ros2 run wakebot_warehouse benchmark` and paste `~/.wakebot/benchmark.md` into an issue.
- Trying it on a system we don't have: your own ROS 2 Jazzy on Ubuntu 24.04 ([how](docs/reference.md#with-your-installed-ros-2-jazzy)), another Linux, or WSL 2.
- A translation of the first steps.
- Telling us where you got stuck at the beginning. We can't see that ourselves any more.

## Pull requests

Fork the repository, make a branch and change what you want. Then run `colcon build` and `colcon test`.

If you changed the wheels, the sensors or the referee, also run `ros2 run wakebot_warehouse verify`. If you changed how the robot drives by itself, try 50 tours in the [flat world](docs/how-it-works.md#the-robot-that-plays-by-itself) first.

In the pull request, say what you changed and why. A picture helps.

## Before you add something big

This project should stay easy for somebody who started with ROS 2 last week. A new feature should be something a beginner can ignore, it shouldn't make the installation harder, and it should work with the normal ROS 2 commands.

Please use simple words in texts and messages, because many users don't speak English as their first language. Only add models, pictures and sounds that you made yourself or that have a free license, and write the license in the [credits](docs/credits.md).
