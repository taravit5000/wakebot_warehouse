// Add-on for the Gazebo window: a small mission card, four camera views, and the keyboard.
#pragma once
#include <map>
#include <memory>
#include <mutex>
#include <string>
#include <vector>

#include <QPointF>
#include <QQuickItem>
#include <QJsonArray>
#include <QSet>
#include <QTimer>

#include <gz/gui/Plugin.hh>
#include <gz/math/Pose3.hh>
#include <gz/msgs/stringmsg.pb.h>
#include <gz/rendering/Camera.hh>
#include <gz/rendering/Scene.hh>
#include <gz/transport/Node.hh>

namespace wakebot
{
/// Something that can hide the robot from the camera: a box with its middle, turn, size, bottom and top.
struct Box
{
  double x, y, yaw, length, width, bottom, top;
  double cos{1}, sin{0}, radius{0};  // from yaw and the size, calculated once
};

/// Where the camera is and what it looks at.
struct Look
{
  gz::math::Vector3d eye, target, up{0, 0, 1};
};

enum View
{
  kFree = 1,    // the normal Gazebo camera: you move it with the mouse. This is how it starts
  kFollow = 2,  // behind the robot
  kRobot = 3,   // through the eyes of the robot
  kAbove = 4    // the warehouse from above
};

class WarehousePanel : public gz::gui::Plugin
{
  Q_OBJECT

public:
  WarehousePanel();
  ~WarehousePanel() override;
  void LoadConfig(const tinyxml2::XMLElement *_xml) override;

signals:  // small first letters: only then QML finds them
  /// The state of the game as JSON, for the card
  void newState(const QString &_json);
  void newView(int _view);
  void newShown(int _shown);
  /// A short message, for example the speed that you chose with + and -
  void newPace(const QString &_text);
  /// How fast the keys drive, in m/s
  void newDrive(const QString &_speed);
  /// How fast the simulation runs, in percent of real time, and if somebody stopped it
  void newSpeed(int _percent, bool _paused);

private slots:
  void SendKeys();
  void OnCommand(const QString &_word);

protected:
  bool eventFilter(QObject *_object, QEvent *_event) override;

private:
  bool OnKey(int _key, const QString &_text, bool _shift, bool _pressed);
  bool OnMouse(QEvent *_event);
  bool OnPicture(QEvent *_event);
  QQuickItem *Picture() const;
  void SizePicture(double _width);
  void Send(const std::string &_text);
  void SetView(int _view);
  void SetShown(int _shown);
  void CountTime(double _sim, double _real, bool _paused);

  void MoveCamera();
  Look Follow(double _dt);
  double FreeLength(const gz::math::Vector3d &_from, const gz::math::Vector3d &_way, double _length) const;
  void CountFrames();
  void ShowRing(const QJsonArray &_ring);

  gz::transport::Node node_;
  gz::transport::Node::Publisher keys_, fps_, click_, eye_;
  QTimer timer_;
  QSet<int> held_;
  bool wasHeld_{false};
  bool looking_{false}, hinted_{false};  // you drag the picture of the robot's camera; we told that this is possible
  QPointF look_, lookFrom_;
  QJsonArray ring_;

  std::mutex mutex_;  // the window and the drawing work in two threads
  gz::rendering::ScenePtr scene_;
  gz::rendering::CameraPtr camera_;
  std::string robotName_{"wakebot"};
  std::vector<Box> boxes_;
  gz::math::Vector3d above_, area_;
  gz::math::Pose3d robot_;
  bool ready_{false}, jump_{false};
  gz::math::Pose3d start_, free_;  // the free camera: at the start, and now
  double startFov_{0};
  int view_{kFree}, shown_{0};  // shown: 0 everything, 1 without the keys, 2 nothing
  double yaw_{0}, orbit_{0}, lift_{0}, zoom_{1.75}, height_{1.0}, distance_{1.75};
  double more_{0}, moreNow_{0};  // how much higher the view is, because of a shelf
  double wantOrbit_{0}, wantLift_{0}, wantZoom_{1.75}, wantHeight_{1.0};  // what the mouse asks for
  QPointF mouse_, moved_;     // where the mouse is, and how far it moved since the last picture
  gz::math::Vector3d pan_;    // the view from above, moved with the mouse
  double pointSize_{0.01};
  double wheel_{0};           // steps of the mouse wheel. A touchpad sends many small parts of a step
  double sim_{0}, real_{0}, pace_{-1};
  bool paused_{false};
  Look now_, before_;
  double blend_{1}, blendTime_{1.2}, fov_{0}, fovBefore_{1.25};
  double last_{0}, counted_{0};
  int frames_{0};
};
}  // namespace wakebot
