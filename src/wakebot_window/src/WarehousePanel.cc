#include "WarehousePanel.hh"

#include <algorithm>
#include <chrono>
#include <cmath>
#include <cstdlib>
#include <sstream>
#include <utility>

#include <QJsonDocument>
#include <QJsonObject>
#include <QKeyEvent>
#include <QMouseEvent>
#include <QQmlProperty>
#include <QQuickItem>
#include <QQuickWindow>
#include <QWheelEvent>

#include <gz/common/MouseEvent.hh>
#include <gz/gui/Application.hh>
#include <gz/gui/GuiEvents.hh>
#include <gz/gui/MainWindow.hh>
#include <gz/math/Angle.hh>
#include <gz/math/Color.hh>
#include <gz/math/Matrix4.hh>
#include <gz/msgs/Utility.hh>
#include <gz/msgs/double.pb.h>
#include <gz/msgs/marker.pb.h>
#include <gz/msgs/pose.pb.h>
#include <gz/msgs/vector3d.pb.h>
#include <gz/msgs/world_stats.pb.h>
#include <gz/plugin/Register.hh>
#include <gz/rendering/RenderEngine.hh>
#include <gz/rendering/RenderingIface.hh>
#include <gz/rendering/Visual.hh>

using gz::math::Vector3d;
namespace events = gz::gui::events;

namespace wakebot
{
namespace
{
constexpr double kMargin = 0.10;  // m, the camera keeps this distance from shelves
constexpr double kTurn = 0.0035;  // rad for every point that you move the mouse: 0.2 degrees
constexpr double kTilt = 0.0025;
constexpr double kPicture = 330, kPictureAngle = 1.05;  // the robot's camera: width in the window, and rad that it sees
const std::map<int, double> kFov{{kFollow, 1.15}, {kRobot, 1.40}, {kAbove, 0.80}};

double Seconds()
{
  return std::chrono::duration<double>(std::chrono::steady_clock::now().time_since_epoch()).count();
}

/// How much of the way to go in dt, for a movement that needs about `time` seconds. The same at 20 and at 144 frames per second.
double Part(double _dt, double _time) { return 1.0 - std::exp(-_dt / _time); }

double Wrap(double _a) { return std::atan2(std::sin(_a), std::cos(_a)); }

Vector3d Mix(const Vector3d &_a, const Vector3d &_b, double _s) { return _a + (_b - _a) * _s; }

/// The bar at the top says "Gazebo Sim", white on white. Put our name there, in a colour that you can read.
void NameBar(const QQuickItem *_item)
{
  for (auto *child : _item->childItems())
  {
    if (child->property("text").toString() == "Gazebo Sim")
    {
      QQmlProperty::write(child, "text", "Wakebot Warehouse");
      QQmlProperty::write(child, "color", QColor("#1C2026"));
    }
    NameBar(child);
  }
}

/// Without this, Gazebo keeps every click in the corner with our slips, also where you see the warehouse.
void LetClicksThrough(QQuickItem *_item)
{
  _item->setAcceptedMouseButtons(Qt::NoButton);
  for (auto *child : _item->childItems())
    LetClicksThrough(child);
}
}  // namespace

WarehousePanel::WarehousePanel() = default;

WarehousePanel::~WarehousePanel() = default;

void WarehousePanel::LoadConfig(const tinyxml2::XMLElement *_xml)
{
  if (this->title.empty())
    this->title = "Wakebot Warehouse";
  // At the end, Gazebo 8 sometimes waits forever for its own drawing thread. There is nothing to save, so leave at once.
  connect(gz::gui::App(), &QCoreApplication::aboutToQuit, [] { std::_Exit(0); });
  if (_xml && _xml->FirstChildElement("quiet"))
    return;  // the normal Gazebo window: no notes, no keys, no camera control of our own

  double x0 = -2, y0 = -6, x1 = 16, y1 = 7;
  if (_xml)
  {
    if (const auto *e = _xml->FirstChildElement("area"); e && e->GetText())
      std::istringstream(e->GetText()) >> x0 >> y0 >> x1 >> y1;
    if (const auto *e = _xml->FirstChildElement("boxes"); e && e->GetText())
    {
      std::istringstream in(e->GetText());
      Box b;
      while (in >> b.x >> b.y >> b.yaw >> b.length >> b.width >> b.bottom >> b.top)
      {
        b.cos = std::cos(b.yaw);
        b.sin = std::sin(b.yaw);
        b.radius = std::hypot(b.length, b.width) / 2 + 2 * kMargin;
        boxes_.push_back(b);
      }
    }
  }
  above_ = Vector3d((x0 + x1) / 2, (y0 + y1) / 2, 0);
  area_ = Vector3d(x1 - x0, y1 - y0, 0);

  keys_ = node_.Advertise<gz::msgs::StringMsg>("/warehouse/keys");
  fps_ = node_.Advertise<gz::msgs::Double>("/warehouse/fps");
  click_ = node_.Advertise<gz::msgs::Vector3d>("/warehouse/click");
  eye_ = node_.Advertise<gz::msgs::Pose>("/warehouse/camera");  // where the view is, in every picture: to test it
  std::function<void(const gz::msgs::StringMsg &)> state = [this](const auto &_m)
  {
    emit this->newState(QString::fromStdString(_m.data()));
    this->ShowRing(QJsonDocument::fromJson(QByteArray::fromStdString(_m.data())).object()["ring"].toArray());
  };
  node_.Subscribe("/warehouse/hud", state);
  std::function<void(const gz::msgs::WorldStatistics &)> stats = [this](const auto &_m)
  {
    const auto seconds = [](const auto &_t) { return _t.sec() + _t.nsec() * 1e-9; };
    this->CountTime(seconds(_m.sim_time()), seconds(_m.real_time()), _m.paused());
  };
  node_.Subscribe("/stats", stats);
  std::function<void(const gz::msgs::StringMsg &)> word = [this](const auto &_m)
  {
    QMetaObject::invokeMethod(this, "OnCommand", Qt::QueuedConnection,
                              Q_ARG(QString, QString::fromStdString(_m.data())));
  };
  node_.Subscribe("/warehouse/view", word);

  connect(&timer_, &QTimer::timeout, this, &WarehousePanel::SendKeys);
  timer_.start(50);

  auto *window = gz::gui::App()->findChild<gz::gui::MainWindow *>();
  NameBar(window->QuickWindow()->contentItem());
  window->QuickWindow()->setTitle("Wakebot Warehouse");
  QTimer::singleShot(1500, this, [this] { LetClicksThrough(this->CardItem()); });
  window->installEventFilter(this);                 // the 3D view: drawing and the mouse
  window->QuickWindow()->installEventFilter(this);  // the keyboard
}

/// A green ring on the floor at the next place: x, y, z, radius. Only you see it, not the cameras of the robot.
void WarehousePanel::ShowRing(const QJsonArray &_ring)
{
  if (_ring == ring_)
    return;
  ring_ = _ring;
  gz::msgs::Marker m;
  m.set_ns("goal");
  m.set_id(1);
  m.set_action(gz::msgs::Marker::DELETE_MARKER);
  if (_ring.size() == 4)
  {
    const double outer = _ring[3].toDouble(), inner = outer - 0.05;
    m.set_action(gz::msgs::Marker::ADD_MODIFY);
    m.set_type(gz::msgs::Marker::TRIANGLE_STRIP);
    m.set_visibility(gz::msgs::Marker::GUI);
    gz::msgs::Set(m.mutable_pose(),
                  gz::math::Pose3d(_ring[0].toDouble(), _ring[1].toDouble(), _ring[2].toDouble(), 0, 0, 0));
    gz::msgs::Set(m.mutable_scale(), Vector3d(1, 1, 1));
    for (int i = 0; i <= 48; ++i)
    {
      const double a = GZ_PI * i / 24, c = std::cos(a), s = std::sin(a);
      gz::msgs::Set(m.add_point(), Vector3d(inner * c, inner * s, 0));
      gz::msgs::Set(m.add_point(), Vector3d(outer * c, outer * s, 0));
    }
    // the same green as the paint around the charger, but a little brighter
    for (auto *color : {m.mutable_material()->mutable_ambient(), m.mutable_material()->mutable_diffuse(),
                        m.mutable_material()->mutable_emissive()})
      gz::msgs::Set(color, gz::math::Color(0.02f, 0.30f, 0.12f, 1.0f));
  }
  node_.Request("/marker", m);
}

// ---- keyboard ----------------------------------------------------------------------------------------------------

void WarehousePanel::Send(const std::string &_text)
{
  gz::msgs::StringMsg m;
  m.set_data(_text);
  keys_.Publish(m);
}

/// While a key is down, say so 20 times per second. When this stops, the robot stops too.
void WarehousePanel::SendKeys()
{
  if (!look_.isNull())  // the picture follows the mouse
  {
    const double size = kPictureAngle / std::max(100.0, this->Picture() ? this->Picture()->width() - 20 : 0.0);
    this->Send("look:" + std::to_string(look_.x() * size) + "," + std::to_string(look_.y() * size));
    look_ = QPointF();
  }
  if (held_.isEmpty() && !wasHeld_)
    return;
  std::string text = "hold:";
  for (const int k : held_)
    text += static_cast<char>(k);
  wasHeld_ = !held_.isEmpty();
  this->Send(text);
}

bool WarehousePanel::OnKey(int _key, const QString &_text, bool _shift, bool _pressed)
{
  // arrow keys work on every keyboard: W A S D is not in one place on all of them
  static const std::map<int, std::pair<char, char>> arrows{{Qt::Key_Up, {'w', 'w'}},
                                                           {Qt::Key_Down, {'s', 's'}},
                                                           {Qt::Key_Left, {'a', 'q'}},
                                                           {Qt::Key_Right, {'d', 'e'}}};
  if (const auto a = arrows.find(_key); a != arrows.end())
  {
    held_.remove(a->second.first);
    held_.remove(a->second.second);
    if (_pressed)
      held_.insert(_shift ? a->second.second : a->second.first);
    this->SendKeys();
    return true;
  }
  if (_key >= Qt::Key_A && _key <= Qt::Key_Z)
  {
    const char c = static_cast<char>('a' + _key - Qt::Key_A);
    if (std::string("wsadqejlik").find(c) != std::string::npos)
    {
      if (_pressed)
        held_.insert(c);
      else
        held_.remove(c);
      this->SendKeys();
      return true;
    }
    if (std::string("vhc").find(c) != std::string::npos)
    {
      if (_pressed)
        this->OnCommand(c == 'v' ? "next" : c == 'h' ? "hide" : "camera");
      return true;
    }
    if (std::string("rnpfumx").find(c) != std::string::npos)
    {
      if (_pressed)
        this->Send(std::string("press:") + c);
      return true;
    }
    return false;
  }
  if (_text == "1" || _text == "2" || _text == "3" || _text == "4" || (_key >= Qt::Key_1 && _key <= Qt::Key_4))
  {
    if (_pressed)
      this->OnCommand(QString::number(_key >= Qt::Key_1 && _key <= Qt::Key_4 ? _key - Qt::Key_0 : _text.toInt()));
    return true;
  }
  if (_key == Qt::Key_Plus || _key == Qt::Key_Equal || _key == Qt::Key_Minus || _key == Qt::Key_Space)
  {
    if (_key == Qt::Key_Space)
      held_.clear();
    if (_pressed)
      this->Send(_key == Qt::Key_Space ? "press: " : _key == Qt::Key_Minus ? "press:-" : "press:+");
    return true;
  }
  return false;
}

// ---- views -------------------------------------------------------------------------------------------------------

/// Words: next, 1, 2, 3, 4, hide, show, camera, say TEXT, speed NUMBER
void WarehousePanel::OnCommand(const QString &_word)
{
  if (_word == "hide" || _word == "show")
    this->SetShown(_word == "show" ? 0 : (shown_ + 1) % 3);
  else if (_word.startsWith("say "))
    emit this->newPace(_word.mid(4));
  else if (_word.startsWith("speed "))
    emit this->newDrive(_word.mid(6));
  else if (_word == "camera")  // small, big, away
  {
    const auto *p = this->Picture();
    const bool away = !p || !p->isVisible(), small = p && p->width() < kPicture + 1;
    if (p && p->window())
      this->SizePicture(away ? kPicture : small ? 0.52 * p->window()->width() : 0.0);
  }
  else if (_word == "next")
    this->SetView(view_ % kAbove + 1);
  else if (const int v = _word.toInt(); v >= kFree && v <= kAbove)
    this->SetView(v);
}

void WarehousePanel::SetView(int _view)
{
  {
    std::lock_guard<std::mutex> lock(mutex_);
    if (_view == kFree)  // back to where you left the free camera. Press 1 again: back to the start
    {
      jump_ = true;
      if (view_ == kFree)
        free_ = start_;
    }
    view_ = _view;
    blend_ = 0;
    blendTime_ = 1.2;
    orbit_ = Wrap(orbit_);
    wantOrbit_ = wantLift_ = 0;
    pan_ = Vector3d::Zero;
  }
  emit this->newView(_view);
}

// ---- the picture of the robot's camera ---------------------------------------------------------------------------

QQuickItem *WarehousePanel::Picture() const
{
  for (auto *p : gz::gui::App()->findChildren<gz::gui::Plugin *>())
    if (p->Title() == "Robot camera")
      return p->CardItem();
  return nullptr;
}

/// 0: away
void WarehousePanel::SizePicture(double _width)
{
  auto *p = this->Picture();
  if (!p || !p->window())
    return;
  p->setVisible(_width > 0);
  if (_width <= 0)
    return;
  const double width = std::clamp(_width, 200.0, std::max(200.0, 0.75 * p->window()->width()));
  p->setWidth(width);
  p->setHeight((width - 20) * 0.75 + 29.5);  // there is a thin empty edge around it
}

/// Drag the picture: the camera on the robot turns. Wheel: bigger, smaller. Double click: straight ahead.
bool WarehousePanel::OnPicture(QEvent *_event)
{
  const auto type = _event->type();
  const auto inside = [this](const QPointF &_at)
  {
    const auto *p = this->Picture();
    return p && p->isVisible() && p->mapRectToScene(p->boundingRect()).contains(_at);
  };
  if (type == QEvent::Wheel)
  {
    const auto *e = static_cast<QWheelEvent *>(_event);
    if (!inside(e->position()))
      return false;
    this->SizePicture(this->Picture()->width() * std::pow(1.1, std::clamp(e->angleDelta().y() / 120.0, -3.0, 3.0)));
    return true;
  }
  const auto *e = static_cast<QMouseEvent *>(_event);
  if (type == QEvent::MouseMove && looking_)
  {
    look_ += e->windowPos() - lookFrom_;  // SendKeys sends it
    lookFrom_ = e->windowPos();
    return true;
  }
  if (type == QEvent::MouseButtonRelease)
    return e->button() == Qt::LeftButton && std::exchange(looking_, false);
  if (!inside(e->windowPos()))
    return false;
  if (type == QEvent::MouseMove)
  {
    if (!e->buttons() && !std::exchange(hinted_, true))
      emit this->newPace("Drag the picture to turn the camera");
    return false;
  }
  if (e->button() != Qt::LeftButton)
    return false;
  if (type == QEvent::MouseButtonDblClick)
    this->Send("press:u");
  else
  {
    looking_ = true;
    lookFrom_ = e->windowPos();
  }
  return true;
}

/// H hides first the keys, and then also the notes, the robot's camera and the buttons, for a clean picture
void WarehousePanel::SetShown(int _shown)
{
  shown_ = _shown;
  for (auto *p : gz::gui::App()->findChildren<gz::gui::Plugin *>())
    if (p != this && p->CardItem() && p->Title() != "3D View" && p->CardItem()->width() > 20)
      p->CardItem()->setVisible(_shown < 2);
  emit this->newShown(_shown);
}

/// How fast the simulation runs. Gazebo's own number jumps all the time, so this is the mean of the last seconds.
void WarehousePanel::CountTime(double _sim, double _real, bool _paused)
{
  const double sim = _sim - sim_, real = _real - real_;
  const bool again = sim < 0 || real < 0 || pace_ < 0;
  if (!again && real < 1.0 && _paused == paused_)
    return;
  sim_ = _sim;
  real_ = _real;
  if (again)
  {
    pace_ = 0;
    return;
  }
  if (!_paused && !paused_ && real > 0.5)
    pace_ = pace_ <= 0 ? sim / real : 0.6 * pace_ + 0.4 * sim / real;
  paused_ = _paused;
  emit this->newSpeed(static_cast<int>(std::lround(100 * std::min(pace_, 1.0))), _paused);
}

/// The mouse turns the view around the robot. The movement comes from the window itself (eventFilter). Gazebo does not tell
/// where the mouse was before, and it forgets events when many come between two pictures.
bool WarehousePanel::OnMouse(QEvent *_event)
{
  std::lock_guard<std::mutex> lock(mutex_);
  const double steps = std::exchange(wheel_, 0.0);
  QPointF moved;
  if (_event->type() == events::DragOnScene::kType)
    moved = std::exchange(moved_, QPointF());
  if (view_ == kFree)
    return false;  // Gazebo's own mouse control
  if (view_ == kAbove)  // the floor moves with the mouse
  {
    pan_ += Vector3d(-moved.x(), moved.y(), 0) * pointSize_;
    pan_.X(std::clamp(pan_.X(), -area_.X(), area_.X()));
    pan_.Y(std::clamp(pan_.Y(), -area_.Y(), area_.Y()));
  }
  else
    wantOrbit_ -= kTurn * moved.x();
  wantLift_ = std::clamp(wantLift_ + kTilt * moved.y(), view_ == kRobot ? -0.6 : -0.35, view_ == kRobot ? 0.6 : 0.85);
  if (_event->type() == events::ScrollOnScene::kType)
  {
    double out = -steps;
    if (std::abs(steps) < 1e-6)  // somebody else sent this event
      out = static_cast<events::ScrollOnScene *>(_event)->Mouse().Scroll().Y() > 0 ? 1 : -1;
    const double way = std::pow(1.12, std::clamp(out, -3.0, 3.0));
    if (view_ == kAbove)
      wantHeight_ = std::clamp(wantHeight_ * way, 0.2, 1.1);
    else
      wantZoom_ = std::clamp(wantZoom_ * way, 0.8, 6.0);
  }
  return true;  // Gazebo's mouse control does not see these clicks
}

/// How far the camera can stand away from a point before a shelf comes in between
double WarehousePanel::FreeLength(const Vector3d &_from, const Vector3d &_way, double _length) const
{
  double free = _length;
  for (const auto &b : boxes_)
  {
    const double c = b.cos, s = b.sin, dx = _from.X() - b.x, dy = _from.Y() - b.y;
    if (std::hypot(dx, dy) > _length + b.radius)
      continue;  // too far away
    const double o[3] = {dx * c + dy * s, -dx * s + dy * c, _from.Z()};
    const double d[3] = {_way.X() * c + _way.Y() * s, -_way.X() * s + _way.Y() * c, _way.Z()};
    const double lo[3] = {-b.length / 2 - kMargin, -b.width / 2 - kMargin, b.bottom - kMargin};
    const double hi[3] = {b.length / 2 + kMargin, b.width / 2 + kMargin, b.top + kMargin};
    double in = -1e9, out = 1e9;
    for (int i = 0; i < 3; ++i)
    {
      if (std::abs(d[i]) < 1e-9)
      {
        if (o[i] < lo[i] || o[i] > hi[i])
          in = 1e9;
        continue;
      }
      const double p = (lo[i] - o[i]) / d[i], q = (hi[i] - o[i]) / d[i];
      in = std::max(in, std::min(p, q));
      out = std::min(out, std::max(p, q));
    }
    if (in < out && in > 0)
      free = std::min(free, in);
  }
  return free;
}

/// Behind the robot. It turns gently. When a shelf is in between, it comes closer, or it looks from higher up.
Look WarehousePanel::Follow(double _dt)
{
  const double turn = Wrap(robot_.Rot().Yaw() - yaw_);
  yaw_ = Wrap(yaw_ + std::clamp(turn * Part(_dt, 0.40), -2.0 * _dt, 2.0 * _dt));
  const Vector3d anchor = robot_.Pos() + Vector3d(0, 0, 0.25);
  const double back = yaw_ + orbit_ + GZ_PI, low = std::clamp(0.47 + lift_, 0.08, 1.35), high = 1.40;
  const auto way = [](double _turn, double _rise)
  { return Vector3d(std::cos(_rise) * std::cos(_turn), std::cos(_rise) * std::sin(_turn), std::sin(_rise)); };
  // How far away it can stand. Shelves beside the view count a little too: so it slows down before it reaches them.
  const auto room = [&](double _rise)
  {
    double length = zoom_;
    for (int i = 0; i < 24; ++i)
    {
      const double side = (i + 1) / 2 * (i % 2 ? 0.1 : -0.1), more = 1.2 * std::abs(side);
      if (more < length)
        length = std::min(length, this->FreeLength(anchor, way(back + side, _rise), length) + more);
    }
    return length;
  };
  const auto cost = [&](double _more) { return _more + 1.3 * (1 - room(std::min(low + _more, high)) / zoom_); };
  // Another height must be clearly better than this one, or the view goes up and down next to every shelf
  double least = cost(more_) - 0.15;
  for (double more = 0; low + more < high; more += 0.08)
  {
    if (const double c = cost(more); c < least)
    {
      least = c;
      more_ = more;
    }
  }
  moreNow_ += (more_ - moreNow_) * Part(_dt, 0.45);
  const double rise = std::min(low + moreNow_, high), length = std::max(0.45, room(rise));
  distance_ += (length - distance_) * Part(_dt, length < distance_ ? 0.15 : 0.80);
  const Vector3d ahead(std::cos(yaw_ + orbit_), std::sin(yaw_ + orbit_), 0);
  Look l;
  l.eye = anchor + way(back, rise) * distance_;
  l.target = robot_.Pos() + Vector3d(0, 0, 0.12) + ahead * (0.45 * distance_ * std::cos(rise));
  return l;
}

void WarehousePanel::MoveCamera()
{
  std::lock_guard<std::mutex> lock(mutex_);
  if (!scene_)
    scene_ = gz::rendering::sceneFromFirstRenderEngine();
  if (!scene_)
    return;
  if (!camera_)
  {
    for (unsigned int i = 0; i < scene_->SensorCount() && !camera_; ++i)
    {
      auto c = std::dynamic_pointer_cast<gz::rendering::Camera>(scene_->SensorByIndex(i));
      if (c && c->HasUserData("user-camera") && std::get<bool>(c->UserData("user-camera")))
        camera_ = c;
    }
    if (!camera_)
      return;
    fov_ = startFov_ = camera_->HFOV().Radian();
    start_ = free_ = camera_->WorldPose();
  }
  const double t = Seconds(), dt = std::clamp(t - last_, 0.0, 0.1);
  last_ = t;
  orbit_ += (wantOrbit_ - orbit_) * Part(dt, 0.07);
  lift_ += (wantLift_ - lift_) * Part(dt, 0.07);
  zoom_ += (wantZoom_ - zoom_) * Part(dt, 0.12);
  height_ += (wantHeight_ - height_) * Part(dt, 0.12);
  const auto robot = scene_->VisualByName(robotName_);
  if (robot)
  {
    robot_ = robot->WorldPose();
    if (!ready_)
    {
      ready_ = true;
      yaw_ = robot_.Rot().Yaw();
    }
  }
  if (view_ == kFree)
  {
    if (std::exchange(jump_, false))
    {
      camera_->SetWorldPose(free_);
      camera_->SetHFOV(gz::math::Angle(fov_ = startFov_));  // the other views are wider or narrower
    }
    free_ = camera_->WorldPose();  // Gazebo moves it, with your mouse
    eye_.Publish(gz::msgs::Convert(free_));
    return;
  }
  if (!ready_)
    return;
  if (blend_ <= 0)
  {
    const auto pose = camera_->WorldPose();
    before_.eye = pose.Pos();
    before_.target = pose.Pos() + pose.Rot().RotateVector(Vector3d(4, 0, 0));
    before_.up = pose.Rot().RotateVector(Vector3d::UnitZ);
    fovBefore_ = camera_->HFOV().Radian();
  }
  Look want;
  if (view_ == kFollow)
    want = this->Follow(dt);
  else if (view_ == kRobot)
  {
    yaw_ = robot_.Rot().Yaw();
    want.eye = robot_.CoordPositionAdd(Vector3d(0.10, 0, 0.24));
    const gz::math::Quaterniond look(0, 0.08 - lift_, -orbit_);  // the mouse moves its head
    want.target = want.eye + robot_.Rot().RotateVector(look.RotateVector(Vector3d(1.5, 0, 0)));
  }
  else
  {
    const double half = std::tan(kFov.at(kAbove) / 2), shape = std::max(0.5, camera_->AspectRatio());
    const double height = 1.06 * std::max(area_.X() / 2 / half, area_.Y() / 2 / half * shape) * height_;
    pointSize_ = 2 * height * half / std::max(1u, camera_->ImageWidth());  // m on the floor for one point of the window
    const Vector3d middle = Mix(robot_.Pos(), above_, std::min(1.0, height_ * height_)) + pan_;
    want.eye = Vector3d(middle.X(), middle.Y(), height);
    want.target = Vector3d(middle.X(), middle.Y(), 0);
    want.up = Vector3d(0, 1, 0);
  }
  blend_ = std::min(1.0, blend_ + std::max(1e-6, dt / blendTime_));
  const double s = blend_ * blend_ * (3 - 2 * blend_);
  now_.eye = Mix(before_.eye, want.eye, s);
  now_.target = Mix(before_.target, want.target, s);
  now_.up = Mix(before_.up, want.up, s).Normalized();
  const auto pose = gz::math::Matrix4d::LookAt(now_.eye, now_.target, now_.up).Pose();
  camera_->SetWorldPose(pose);
  eye_.Publish(gz::msgs::Convert(pose));
  const double fov = fovBefore_ + (kFov.at(view_) - fovBefore_) * s;
  if (std::abs(fov - fov_) > 1e-4)
  {
    camera_->SetHFOV(gz::math::Angle(fov));
    fov_ = fov;
  }
}

void WarehousePanel::CountFrames()
{
  ++frames_;
  const double t = Seconds();
  if (t - counted_ < 1.0)
    return;
  gz::msgs::Double m;
  m.set_data(frames_ / (t - counted_));
  if (counted_ > 0)
    fps_.Publish(m);
  counted_ = t;
  frames_ = 0;
}

bool WarehousePanel::eventFilter(QObject *_object, QEvent *_event)
{
  const auto type = _event->type();
  if (type == events::PreRender::kType)
    this->MoveCamera();
  else if (type == events::Render::kType)
    this->CountFrames();
  else if (type == events::DragOnScene::kType || type == events::ScrollOnScene::kType ||
           type == events::LeftClickOnScene::kType || type == events::RightClickOnScene::kType ||
           type == events::MousePressOnScene::kType)
  {
    if (this->OnMouse(_event))
      return true;
  }
  else if (type == events::LeftClickToScene::kType)
  {
    // the game looks which box is here, and answers with a card
    const auto point = static_cast<events::LeftClickToScene *>(_event)->Point();
    gz::msgs::Vector3d m;
    m.set_x(point.X());
    m.set_y(point.Y());
    m.set_z(point.Z());
    click_.Publish(m);
  }
  else if ((type == QEvent::MouseButtonPress || type == QEvent::MouseMove || type == QEvent::MouseButtonRelease ||
            type == QEvent::MouseButtonDblClick || type == QEvent::Wheel) &&
           this->OnPicture(_event))
    return true;
  else if (type == QEvent::MouseButtonPress || type == QEvent::MouseMove)
  {
    const auto *e = static_cast<QMouseEvent *>(_event);
    std::lock_guard<std::mutex> lock(mutex_);
    if (type == QEvent::MouseButtonPress)
      moved_ = QPointF();
    else if (e->buttons())
      moved_ += e->windowPos() - mouse_;
    mouse_ = e->windowPos();
  }
  else if (type == QEvent::Wheel)
  {
    std::lock_guard<std::mutex> lock(mutex_);
    wheel_ += static_cast<QWheelEvent *>(_event)->angleDelta().y() / 120.0;
  }
  else if (type == QEvent::KeyPress || type == QEvent::KeyRelease)
  {
    const auto *e = static_cast<QKeyEvent *>(_event);
    if (!(e->modifiers() & (Qt::ControlModifier | Qt::AltModifier | Qt::MetaModifier)))
    {
      if (e->isAutoRepeat())
        return true;
      if (this->OnKey(e->key(), e->text(), e->modifiers() & Qt::ShiftModifier, type == QEvent::KeyPress))
        return true;
    }
  }
  else if (type == QEvent::FocusOut || type == QEvent::WindowDeactivate)
    held_.clear(), looking_ = false;  // you went to another window: let go of all keys
  return QObject::eventFilter(_object, _event);
}
}  // namespace wakebot

GZ_ADD_PLUGIN(wakebot::WarehousePanel, gz::gui::Plugin)
