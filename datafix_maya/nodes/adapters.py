from datafix.core import Adapter
from datafix_maya import types


class MaterialAdapter(Adapter):
    """
    Lets a validator with required_type = Material also check materials collected by their node type, e.g. Lambert.
    Not registered by default, use session.register_adapter(MaterialAdapter())
    """

    # Nodes classified as shader/surface or shader/volume in the Maya docs, and the shaders of the shaderFX plugin.
    # Textures can be connected to a shading group too, but aren't materials.
    input_types = [
        types.Anisotropic,
        types.Blinn,
        types.EnvFog,
        types.HairTubeShader,
        types.Lambert,
        types.LayeredShader,
        types.LightFog,
        types.OceanShader,
        types.ParticleCloud,
        types.Phong,
        types.PhongE,
        types.RampShader,
        types.ShaderfxGameHair,
        types.ShaderfxShader,
        types.ShadingMap,
        types.StandardSurface,
        types.StingrayPBS,
        types.SurfaceShader,
        types.UseBackground,
        types.VolumeFog,
        types.VolumeShader,
    ]
    type_output = types.Material

    def adapt(self, data: str):
        return types.Material(data)
