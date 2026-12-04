"""Materiales del fuego del archivo (tanda de físicas y experiencia visual, 04-12-2026).

Antes las llamas eran esferas con M_Ascua (se veían como globos de luz) y el humo, esferas con M_Humo (bolas naranjas
sobre el tejado). Aquí se hacen dos materiales para planos que miran a la cámara (los coloca TarsisFinales.cpp):

  M_Llama      sin luz y aditivo. La forma de la llama es de procedimiento (un nodo Custom): ruido que sube, un cuerpo
               ancho abajo que se estrecha y se retuerce hacia la punta, y color de rojo a amarillo según la intensidad.
               Parámetros: Semilla (cada llama distinta), Brillo, Velocidad.
  M_HumoFuego  translúcido con luz volumétrica sin dirección (solo se ve donde le da luz: el resplandor del fuego, una
               farola): una bocanada redonda comida por ruido que gira despacio. Parámetros: Semilla, Opacidad.
  M_Chispa     sin luz y aditivo: un punto con halo. Parámetro: Brillo.

La idea de llama por ruido que sube con máscara de gota es la de siempre en sombreadores de fuego; el código es propio.
El humo iluminado por la niebla y las luces es lo que cuenta Kovalovs de The Last of Us Part II (ver
docs/tanda-fisicas-visual.md).

Uso en el editor (sin PIE):  py tools/unreal/visual_fuego.py      Deja el resultado en builtins._visual_fuego.
"""
import builtins
import unreal

DM = '/Game/Tarsis/Materiales'
mel = unreal.MaterialEditingLibrary
eal = unreal.EditorAssetLibrary
tools = unreal.AssetToolsHelpers.get_asset_tools()
E_ = {'estado': 'haciendo', 'notas': []}
builtins._visual_fuego = E_

RUIDO = '''
struct LH { static float h(float2 p) { return frac(sin(dot(p, float2(127.1, 311.7))) * 43758.5453); }
            static float n(float2 p) { float2 i = floor(p); float2 f = frac(p); f = f * f * (3.0 - 2.0 * f);
                return lerp(lerp(h(i), h(i + float2(1, 0)), f.x), lerp(h(i + float2(0, 1)), h(i + float2(1, 1)), f.x), f.y); }
            static float fbm(float2 p) { float s = 0.0; float a = 0.5; for (int k = 0; k < 4; k++) { s += a * n(p); p = p * 2.03 + 17.0; a *= 0.5; } return s; } };
'''

LLAMA = RUIDO + '''
float v = 1.0 - UV.y;                       // 0 abajo, 1 en la punta
float u = UV.x - 0.5;
float t = T * Vel;
float n1 = LH::fbm(float2(UV.x * 3.1 + S * 7.3, v * 2.4 - t * 1.7 + S * 3.1));
float n2 = LH::fbm(float2(UV.x * 5.7 - S * 2.9, v * 4.1 - t * 2.9 + S * 11.0));
float ladeo = (n1 - 0.47) * 0.42 * v;        // se retuerce mas cuanto mas arriba
float ancho = lerp(0.44, 0.03, pow(v, 0.65));
float cuerpo = saturate(1.0 - abs(u + ladeo) / ancho);
float punta = saturate(n2 * 1.55 + 0.62 - v * 1.5);
float I = cuerpo * cuerpo * punta * smoothstep(0.0, 0.07, v) * smoothstep(0.0, 0.05, 0.5 - abs(u));
float3 c = lerp(float3(1.0, 0.16, 0.02), float3(1.0, 0.46, 0.06), saturate(I * 1.8));
c = lerp(c, float3(1.0, 0.80, 0.36), saturate(I * I * 1.7 - 0.3));
return float4(c, saturate(I * 2.6));     // rgb: el color; a: lo que tapa
'''

HUMO = RUIDO + '''
float2 q = UV - 0.5;
float r = length(q) * 2.0;
float g = T * 0.07 + S * 6.0;
float2 rq = float2(q.x * cos(g) - q.y * sin(g), q.x * sin(g) + q.y * cos(g));
float n = LH::fbm(rq * 4.2 + float2(S * 9.1, S * 4.7 - T * 0.11));
float borde = saturate(1.0 - r);
return saturate(borde * borde * 1.6 * (0.35 + n * 1.1) - 0.12);
'''

CHISPA = '''
float2 q = UV - 0.5;
float r = length(q) * 2.0;
return saturate(1.0 - r) * saturate(1.0 - r) + saturate(1.0 - r * 3.0) * 3.0;
'''


def nota(*a):
    t = ' '.join(str(x) for x in a)
    E_['notas'].append(t)
    unreal.log('[Tarsis] visual_fuego ' + t)


def nuevo(nombre):
    ruta = '%s/%s' % (DM, nombre)
    if eal.does_asset_exist(ruta):
        m = eal.load_asset(ruta)
        mel.delete_all_material_expressions(m)
        return m
    return tools.create_asset(nombre, DM, unreal.Material, unreal.MaterialFactoryNew())


def E(m, cls, x, y):
    return mel.create_material_expression(m, cls, x, y)


def conecta(a, b, entrada, salida=''):
    if not mel.connect_material_expressions(a, salida, b, entrada):
        nota('AVISO: no conecta', a.get_name(), salida, '->', b.get_name(), entrada)


def escalar(m, nombre, valor, x, y):
    p = E(m, unreal.MaterialExpressionScalarParameter, x, y)
    p.set_editor_property('parameter_name', nombre)
    p.set_editor_property('default_value', valor)
    return p


def custom(m, codigo, entradas, tipo, x, y, nombre):
    cu = E(m, unreal.MaterialExpressionCustom, x, y)
    cu.set_editor_property('code', codigo)
    cu.set_editor_property('output_type', tipo)
    cu.set_editor_property('description', nombre)
    ins = []
    for n in entradas:
        ci = unreal.CustomInput()
        ci.set_editor_property('input_name', n)
        ins.append(ci)
    cu.set_editor_property('inputs', ins)
    return cu


def llama():
    m = nuevo('M_Llama')
    m.set_editor_property('shading_model', unreal.MaterialShadingModel.MSM_UNLIT)
    # Translucido, no aditivo (04-12-2026, vistas las capturas): sumada a una pared ya encendida por el fuego la llama
    # no se distinguia, y de cerca echaba un velo naranja por toda la pantalla. Asi tapa lo que tiene detras.
    m.set_editor_property('blend_mode', unreal.BlendMode.BLEND_TRANSLUCENT)
    m.set_editor_property('two_sided', True)
    uv = E(m, unreal.MaterialExpressionTextureCoordinate, -900, 0)
    t = E(m, unreal.MaterialExpressionTime, -900, 120)
    s = escalar(m, 'Semilla', 0.0, -900, 220)
    vel = escalar(m, 'Velocidad', 1.0, -900, 320)
    cu = custom(m, LLAMA, ('UV', 'T', 'S', 'Vel'), unreal.CustomMaterialOutputType.CMOT_FLOAT4, -520, 80, 'TarsisLlama')
    conecta(uv, cu, 'UV'); conecta(t, cu, 'T'); conecta(s, cu, 'S'); conecta(vel, cu, 'Vel')
    rgb = E(m, unreal.MaterialExpressionComponentMask, -360, 60)
    for k, v in (('r', True), ('g', True), ('b', True), ('a', False)):
        rgb.set_editor_property(k, v)
    alfa = E(m, unreal.MaterialExpressionComponentMask, -360, 240)
    for k, v in (('r', False), ('g', False), ('b', False), ('a', True)):
        alfa.set_editor_property(k, v)
    conecta(cu, rgb, ''); conecta(cu, alfa, '')
    b = escalar(m, 'Brillo', 4.0, -520, 360)
    mu = E(m, unreal.MaterialExpressionMultiply, -220, 120)
    conecta(rgb, mu, 'A'); conecta(b, mu, 'B')
    mel.connect_material_property(mu, '', unreal.MaterialProperty.MP_EMISSIVE_COLOR)
    op = escalar(m, 'Opacidad', 1.0, -520, 460)      # el juego la baja en la llama que tienes pegada a la cara
    mo = E(m, unreal.MaterialExpressionMultiply, -220, 300)
    conecta(alfa, mo, 'A'); conecta(op, mo, 'B')
    mel.connect_material_property(mo, '', unreal.MaterialProperty.MP_OPACITY)
    mel.recompile_material(m); eal.save_loaded_asset(m, False)
    nota('M_Llama')


def humo():
    m = nuevo('M_HumoFuego')
    m.set_editor_property('blend_mode', unreal.BlendMode.BLEND_TRANSLUCENT)
    m.set_editor_property('two_sided', True)
    try:
        m.set_editor_property('translucency_lighting_mode', unreal.TranslucencyLightingMode.TLM_VOLUMETRIC_NON_DIRECTIONAL)
    except Exception as ex:
        nota('AVISO: sin luz volumetrica en el humo:', repr(ex))
    c = E(m, unreal.MaterialExpressionConstant3Vector, -520, -120)
    c.set_editor_property('constant', unreal.LinearColor(0.085, 0.08, 0.075, 1.0))
    mel.connect_material_property(c, '', unreal.MaterialProperty.MP_BASE_COLOR)
    uv = E(m, unreal.MaterialExpressionTextureCoordinate, -900, 60)
    t = E(m, unreal.MaterialExpressionTime, -900, 160)
    s = escalar(m, 'Semilla', 0.0, -900, 260)
    cu = custom(m, HUMO, ('UV', 'T', 'S'), unreal.CustomMaterialOutputType.CMOT_FLOAT1, -520, 120, 'TarsisHumo')
    conecta(uv, cu, 'UV'); conecta(t, cu, 'T'); conecta(s, cu, 'S')
    op = escalar(m, 'Opacidad', 0.5, -520, 320)
    mu = E(m, unreal.MaterialExpressionMultiply, -220, 160)
    conecta(cu, mu, 'A'); conecta(op, mu, 'B')
    mel.connect_material_property(mu, '', unreal.MaterialProperty.MP_OPACITY)
    rg = E(m, unreal.MaterialExpressionConstant, -220, 320)
    rg.set_editor_property('r', 1.0)
    mel.connect_material_property(rg, '', unreal.MaterialProperty.MP_ROUGHNESS)
    mel.recompile_material(m); eal.save_loaded_asset(m, False)
    nota('M_HumoFuego')


def chispa():
    m = nuevo('M_Chispa')
    m.set_editor_property('shading_model', unreal.MaterialShadingModel.MSM_UNLIT)
    m.set_editor_property('blend_mode', unreal.BlendMode.BLEND_ADDITIVE)
    m.set_editor_property('two_sided', True)
    uv = E(m, unreal.MaterialExpressionTextureCoordinate, -900, 0)
    cu = custom(m, CHISPA, ('UV',), unreal.CustomMaterialOutputType.CMOT_FLOAT1, -520, 40, 'TarsisChispa')
    conecta(uv, cu, 'UV')
    col = E(m, unreal.MaterialExpressionConstant3Vector, -520, 200)
    col.set_editor_property('constant', unreal.LinearColor(1.0, 0.42, 0.08, 1.0))
    b = escalar(m, 'Brillo', 14.0, -520, 320)
    m1 = E(m, unreal.MaterialExpressionMultiply, -260, 80)
    conecta(cu, m1, 'A'); conecta(col, m1, 'B')
    m2 = E(m, unreal.MaterialExpressionMultiply, -80, 160)
    conecta(m1, m2, 'A'); conecta(b, m2, 'B')
    mel.connect_material_property(m2, '', unreal.MaterialProperty.MP_EMISSIVE_COLOR)
    mel.recompile_material(m); eal.save_loaded_asset(m, False)
    nota('M_Chispa')


try:
    llama()
    humo()
    chispa()
    E_['estado'] = 'terminado'
except Exception as ex:
    E_['estado'] = 'error: %r' % ex
    raise
