// Shows a 64 x 37 picture as glowing dots on one visual in Gazebo.
// Listens to a gz.msgs.Image topic (bridged from ROS), and draws it with a small shader.
#include <dlfcn.h>

#include <algorithm>
#include <filesystem>
#include <memory>
#include <mutex>
#include <string>
#include <vector>

#include <gz/msgs/image.pb.h>
#include <gz/plugin/Register.hh>
#include <gz/rendering/Material.hh>
#include <gz/rendering/RenderEngine.hh>
#include <gz/rendering/RenderingIface.hh>
#include <gz/rendering/Scene.hh>
#include <gz/rendering/ShaderParams.hh>
#include <gz/rendering/Visual.hh>
#include <gz/sim/EntityComponentManager.hh>
#include <gz/sim/EventManager.hh>
#include <gz/sim/System.hh>
#include <gz/sim/rendering/Events.hh>
#include <gz/transport/Node.hh>

namespace wakebot_screen
{
class DotScreen : public gz::sim::System, public gz::sim::ISystemConfigure
{
  static constexpr int kW = 64, kH = 37, kPerFloat = 6, kFloats = (kW * kH + kPerFloat - 1) / kPerFloat;

public:
  void Configure(const gz::sim::Entity &_entity, const std::shared_ptr<const sdf::Element> &_sdf,
                 gz::sim::EntityComponentManager &, gz::sim::EventManager &_events) override
  {
    entity_ = _entity;
    shaders_ = _sdf->Get<std::string>("shaders", "").first;
    if (shaders_.empty())
      shaders_ = ShadersNextToLibrary();
    const auto topic = _sdf->Get<std::string>("topic", "/screen/dots").first;
    data_.assign(kFloats, 0.0f);
    node_.Subscribe(topic, &DotScreen::OnImage, this);
    connection_ = _events.Connect<gz::sim::events::SceneUpdate>([this] { this->OnRender(); });
  }

private:
  static void Here() {}

  // The library is in <install>/lib, the shaders are in <install>/share/wakebot_screen/shaders
  static std::string ShadersNextToLibrary()
  {
    Dl_info info;
    if (!dladdr(reinterpret_cast<void *>(&DotScreen::Here), &info) || !info.dli_fname)
      return "";
    const auto lib = std::filesystem::absolute(info.dli_fname);
    return (lib.parent_path().parent_path() / "share" / "wakebot_screen" / "shaders").string();
  }

  void OnImage(const gz::msgs::Image &_msg)
  {
    if (_msg.width() != kW || _msg.height() != kH || _msg.data().size() < static_cast<size_t>(kW * kH * 3))
      return;
    const auto *p = reinterpret_cast<const unsigned char *>(_msg.data().data());
    const size_t step = _msg.step() ? _msg.step() : kW * 3;
    if (_msg.data().size() < step * kH)
      return;
    // 4 bits a dot: 1 for red, 3 for brightness. Six dots fit exactly in one float.
    std::vector<float> out(kFloats, 0.0f);
    for (int i = 0; i < kFloats; ++i)
    {
      unsigned v = 0, mul = 1;
      for (int k = 0; k < kPerFloat; ++k, mul *= 16)
      {
        const int n = i * kPerFloat + k;
        if (n >= kW * kH)
          break;
        const auto *c = p + (n / kW) * step + (n % kW) * 3;
        const int top = std::max({c[0], c[1], c[2]});
        const unsigned level = (top * 7 + 127) / 255;
        v += mul * (level + ((c[0] > 2 * c[1] && level) ? 8u : 0u));
      }
      out[i] = static_cast<float>(v);
    }
    std::lock_guard<std::mutex> lock(mutex_);
    data_.swap(out);
    dirty_ = true;
  }

  void OnRender()
  {
    if (!scene_)
      scene_ = gz::rendering::sceneFromFirstRenderEngine();
    if (!scene_ || !scene_->IsInitialized())
      return;
    if (!material_ && !this->Attach())
      return;
    std::lock_guard<std::mutex> lock(mutex_);
    if (!dirty_)
      return;
    (*material_->FragmentShaderParams())["dots"].UpdateBuffer(data_.data());
    dirty_ = false;
  }

  bool Attach()
  {
    gz::rendering::VisualPtr visual;
    for (unsigned i = 0; i < scene_->VisualCount() && !visual; ++i)
    {
      auto v = scene_->VisualByIndex(i);
      if (!v || !v->HasUserData("gazebo-entity"))
        continue;
      const auto data = v->UserData("gazebo-entity");
      if (const auto *id = std::get_if<uint64_t>(&data); id && *id == entity_)
        visual = v;
    }
    if (!visual)
      return false;
    auto mat = scene_->CreateMaterial();
    mat->SetVertexShader(shaders_ + "/dots.vert");
    mat->SetFragmentShader(shaders_ + "/dots.frag");
    visual->SetMaterial(mat);
    scene_->DestroyMaterial(mat);
    material_ = visual->Material();
    if (!material_)
      return false;
    // Ask the renderer to fill in this matrix by itself. Without it, nothing is drawn.
    (*material_->VertexShaderParams())["worldviewproj_matrix"] = 1;
    (*material_->FragmentShaderParams())["dots"].InitializeBuffer(kFloats);
    std::lock_guard<std::mutex> lock(mutex_);
    dirty_ = true;
    return true;
  }

  gz::sim::Entity entity_{gz::sim::kNullEntity};
  std::string shaders_;
  gz::transport::Node node_;
  gz::common::ConnectionPtr connection_;
  gz::rendering::ScenePtr scene_;
  gz::rendering::MaterialPtr material_;
  std::mutex mutex_;
  std::vector<float> data_;
  bool dirty_{true};
};
}  // namespace wakebot_screen

GZ_ADD_PLUGIN(wakebot_screen::DotScreen, gz::sim::System, wakebot_screen::DotScreen::ISystemConfigure)
