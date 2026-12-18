"""Monta o Campo Aberto de Veldrava dentro do Unreal e importa os bonecos que o jogo usa.

Roda sozinho na primeira abertura do projeto. Depois: menu Cardinal > Montar mundo.
Lê os modelos de Origem/ (feitos por Fonte/gerar_cena.py) e o lobo e o cavaleiro de cliente-unity/Assets/Artes.
"""
import json
import traceback
from pathlib import Path

import unreal

FASE = "/Game/Cena/Veldrava"
PASTA = "/Game/Cena"

# ------------------------------------------------------------ o que dá para mexer à vontade
SOL_ALTURA = -24.0          # graus: mais perto de 0 = sol mais baixo, sombras mais compridas
SOL_LADO = 27.7
SOL_FORCA = 8.0
NEVOA = 0.018
EXPOSICAO = -0.1

# quem segura quem anda; o resto (copas, capim, flores, brasas) deixa passar
SOLIDOS = ("terreno", "troncos", "ruina", "casa", "pedras")
ANIMACOES = ("rig_medium_general", "rig_medium_movementbasic", "rig_medium_combatmelee", "rig_medium_combatranged")

# sem esta permissão o Unreal troca o material por um cinza em modelos com esqueleto
DE_ESQUELETO = ("M_cavaleiro", "M_mestra", "M_pelo_cinza", "M_clarao", "M_malha_de_aco")
DE_INSTANCIA_DAS_TERRAS = ("M_folhas", "M_copa_aberta", "M_casca", "M_capim", "M_pedra")      # árvores, rochas e capim do Andar: muitas cópias da mesma peça
DE_INSTANCIA = ("M_faisca_ouro", "M_faisca_fogo", "M_faisca_azul")

PROJETO = Path(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()))
ORIGEM = PROJETO / "Origem"
ARTES = PROJETO.parent / "cliente-unity" / "Assets" / "Artes"

mel = unreal.MaterialEditingLibrary
biblio = unreal.EditorAssetLibrary
P = unreal.MaterialProperty
avisos = []


def tentar(nome, f, *a):
    """Um passo que falha vira aviso; o resto da cena continua."""
    try:
        return f(*a)
    except Exception as e:
        avisos.append(f"{nome}: {e}")
        unreal.log_warning(f"Cardinal: {nome} falhou\n{traceback.format_exc()}")


def lugar(p):
    """Metros, com Y para o norte -> centímetros do Unreal (Y invertido)."""
    return unreal.Vector(p[0] * 100.0, -p[1] * 100.0, p[2] * 100.0)


# ------------------------------------------------------------ importação
def importar(arquivo, destino, opcoes=None):
    t = unreal.AssetImportTask()
    for k, v in dict(filename=str(arquivo), destination_path=destino, automated=True, replace_existing=True, save=False).items():
        t.set_editor_property(k, v)
    if opcoes:
        t.set_editor_property("options", opcoes)
    unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks([t])
    achados = [unreal.load_asset(str(p)) for p in t.get_editor_property("imported_object_paths")]
    return [a for a in achados if a]


def da_pasta(pasta, tipo):
    """O importador só devolve o item principal; as animações ficam na pasta, e é lá que se procura."""
    return do_tipo([unreal.load_asset(str(p)) for p in biblio.list_assets(pasta, recursive=True)], tipo)


def do_tipo(assets, tipo):
    return [a for a in assets if isinstance(a, tipo)]


def opcoes_malha():
    o = unreal.FbxImportUI()
    for k, v in dict(automated_import_should_detect_type=False, mesh_type_to_import=unreal.FBXImportType.FBXIT_STATIC_MESH,
                     import_mesh=True, import_as_skeletal=False, import_animations=False, import_materials=False, import_textures=False).items():
        o.set_editor_property(k, v)
    d = o.get_editor_property("static_mesh_import_data")
    for k, v in dict(combine_meshes=True, build_nanite=False, auto_generate_collision=False,
                     normal_import_method=unreal.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS).items():
        d.set_editor_property(k, v)
    return o


def opcoes_boneco(esqueleto=None):
    o = unreal.FbxImportUI()
    so_anim = esqueleto is not None
    tipo = unreal.FBXImportType.FBXIT_ANIMATION if so_anim else unreal.FBXImportType.FBXIT_SKELETAL_MESH
    for k, v in dict(automated_import_should_detect_type=False, mesh_type_to_import=tipo, import_mesh=not so_anim, import_as_skeletal=True,
                     import_animations=True, import_materials=not so_anim, import_textures=not so_anim).items():
        o.set_editor_property(k, v)
    if so_anim:
        o.set_editor_property("skeleton", esqueleto)
    return o


# ------------------------------------------------------------ materiais
class Material:
    def __init__(self, nome):
        caminho = f"{PASTA}/Materiais/M_{nome}"
        if biblio.does_asset_exist(caminho):
            self.m = unreal.load_asset(caminho)
            mel.delete_all_material_expressions(self.m)
        else:
            self.m = unreal.AssetToolsHelpers.get_asset_tools().create_asset(f"M_{nome}", f"{PASTA}/Materiais", unreal.Material, unreal.MaterialFactoryNew())
        self.n = 0

    def no(self, tipo, **props):
        self.n += 1
        e = mel.create_material_expression(self.m, getattr(unreal, "MaterialExpression" + tipo), -300 - 220 * (self.n % 4), 130 * self.n)
        for k, v in props.items():
            e.set_editor_property(k, v)
        return e

    def ligar(self, de, para, entrada, saida=""):
        if not mel.connect_material_expressions(de, saida, para, entrada):
            raise RuntimeError(f"não liguei {entrada or 'entrada'}")
        return para

    def sair(self, de, prop, saida=""):
        if not mel.connect_material_property(de, saida, prop):
            raise RuntimeError(f"não liguei {prop}")

    def conta(self, tipo, a, b):
        e = self.no(tipo)
        self.ligar(a, e, "A")
        self.ligar(b, e, "B")
        return e

    def numero(self, v):
        return self.no("Constant", r=v)

    def cor(self, r, g, b):
        return self.no("Constant3Vector", constant=unreal.LinearColor(r, g, b, 1))

    def pronto(self):
        if self.m.get_name() in DE_ESQUELETO:
            mel.set_material_usage(self.m, unreal.MaterialUsage.MATUSAGE_SKELETAL_MESH)
        if self.m.get_name() in DE_INSTANCIA + DE_INSTANCIA_DAS_TERRAS:
            mel.set_material_usage(self.m, unreal.MaterialUsage.MATUSAGE_INSTANCED_STATIC_MESHES)
        mel.recompile_material(self.m)
        return self.m


def vento(m, forca):
    """Balanço leve: a base (V = 1 no Unreal) fica parada e a ponta se move."""
    fase = m.conta("Add", m.conta("DotProduct", m.no("WorldPosition"), m.cor(.004, .0027, 0)), m.conta("Multiply", m.no("Time"), m.numero(.28)))
    seno = m.ligar(fase, m.no("Sine", period=1.0), "")
    v = m.ligar(m.no("TextureCoordinate"), m.no("ComponentMask", r=False, g=True, b=False, a=False), "")
    ponta = m.ligar(v, m.no("OneMinus"), "")
    m.sair(m.conta("Multiply", m.conta("Multiply", seno, ponta), m.cor(forca, forca * .6, 0)), P.MP_WORLD_POSITION_OFFSET)


def material_textura(nome, textura, detalhe=None, repete=64.0):
    m = Material(nome)
    folha = nome in ("folhas", "capim", "flores")
    if folha:
        m.m.set_editor_property("two_sided", True)
        m.m.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_TWO_SIDED_FOLIAGE)
    t = m.no("TextureSample", texture=textura)
    if detalhe:
        # o terreno usa uma imagem só para 160 m; o grão repetido a cada 2,5 m devolve a nitidez de perto
        g = m.no("TextureSample", texture=detalhe)
        m.ligar(m.no("TextureCoordinate", u_tiling=repete, v_tiling=repete), g, "UVs")
        soma = m.no("Multiply")
        m.ligar(t, soma, "A", "RGB")
        m.ligar(g, soma, "B", "RGB")
        m.sair(soma, P.MP_BASE_COLOR)
    else:
        m.sair(t, P.MP_BASE_COLOR, "RGB")
    m.sair(m.numero(.45 if nome == "ferro" else .88), P.MP_ROUGHNESS)
    m.sair(m.numero(.2), P.MP_SPECULAR)
    if nome == "ferro":
        m.sair(m.numero(.8), P.MP_METALLIC)
    if folha:
        luz = m.no("Multiply")
        m.ligar(t, luz, "A", "RGB")
        m.ligar(m.numero(.55), luz, "B")
        m.sair(luz, P.MP_SUBSURFACE_COLOR)
        tentar(f"vento em {nome}", vento, m, 2.0 if nome == "folhas" else 7.0)
    return m.pronto()


ABRE_A_COPA = """
// Pos e Alvo saem da camera: Pos e a folha, Alvo e quem joga. Abre um cone entre os dois; atras da pessoa a copa fica inteira.
float Longe = length(Alvo.xyz);
float3 Rumo = Alvo.xyz / max(Longe, 1.0);
float Frente = dot(Pos.xyz, Rumo);
float Lado = length(Pos.xyz - Rumo * Frente);
float Raio = 170.0 + 0.35 * max(Frente, 0.0);
float Fica = max(smoothstep(Raio * 0.75, Raio * 1.15, Lado), smoothstep(Longe - 40.0, Longe + 80.0, Frente));
float2 Ponto = Parameters.SvPosition.xy + 5.588238 * fmod(floor(Tempo * 60.0), 8.0);
float Grao = frac(52.9829189 * frac(dot(Ponto, float2(0.06711056, 0.00583715))));
return Fica > Grao ? 1.0 : 0.0;
"""


def material_copa_aberta():
    """As mesmas folhas, que se abrem entre a câmera e a pessoa. O jogo só a usa nas copas de perto; a sombra fica inteira."""
    m = Material("copa_aberta")
    m.m.set_editor_property("two_sided", True)
    m.m.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_TWO_SIDED_FOLIAGE)
    m.m.set_editor_property("blend_mode", unreal.BlendMode.BLEND_MASKED)
    t = m.no("TextureSample", texture=unreal.load_asset(f"{PASTA}/Texturas/folhas"))
    m.sair(t, P.MP_BASE_COLOR, "RGB")
    m.sair(m.numero(.88), P.MP_ROUGHNESS)
    m.sair(m.numero(.2), P.MP_SPECULAR)
    luz = m.no("Multiply")
    m.ligar(t, luz, "A", "RGB")
    m.ligar(m.numero(.55), luz, "B")
    m.sair(luz, P.MP_SUBSURFACE_COLOR)
    tentar("vento em copa_aberta", vento, m, 2.0)
    entradas = []
    for nome in ("Pos", "Alvo", "Tempo"):
        e = unreal.CustomInput()
        e.set_editor_property("input_name", nome)
        entradas.append(e)
    abre = m.no("Custom", code=ABRE_A_COPA, inputs=entradas, output_type=unreal.CustomMaterialOutputType.CMOT_FLOAT1)
    m.ligar(m.no("WorldPosition", world_position_shader_offset=unreal.WorldPositionIncludedOffsets.WPT_CAMERA_RELATIVE), abre, "Pos")
    m.ligar(m.no("VectorParameter", parameter_name="Alvo", default_value=unreal.LinearColor(0, 0, 0, 0)), abre, "Alvo")
    m.ligar(m.no("Time"), abre, "Tempo")
    sombra = m.no("ShadowReplace")
    m.ligar(abre, sombra, "Default")
    m.ligar(m.numero(1.0), sombra, "Shadow")
    m.sair(sombra, P.MP_OPACITY_MASK)
    return m.pronto()


def copa_aberta():
    """Se algo falha no meio, nada fica pela metade: sem ela o jogo usa a folha de sempre."""
    caminho = f"{PASTA}/Materiais/M_copa_aberta"
    try:
        material_copa_aberta()
    except Exception:
        if biblio.does_asset_exist(caminho):
            biblio.delete_asset(caminho)
        raise


def material_luz(nome, r, g, b, forca):
    m = Material(nome)
    m.m.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_UNLIT)
    m.m.set_editor_property("two_sided", True)
    m.sair(m.conta("Multiply", m.cor(r, g, b), m.numero(forca)), P.MP_EMISSIVE_COLOR)
    return m.pronto()


def material_clarao():
    """Brilho somado por cima do corpo; o jogo muda a cor e a força."""
    m = Material("clarao")
    m.m.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_UNLIT)
    m.m.set_editor_property("blend_mode", unreal.BlendMode.BLEND_ADDITIVE)
    cor = m.no("VectorParameter", parameter_name="Cor", default_value=unreal.LinearColor(1, 1, 1, 1))
    forca = m.no("ScalarParameter", parameter_name="Forca", default_value=0.0)
    m.sair(m.conta("Multiply", m.conta("Multiply", cor, forca), m.numero(5.0)), P.MP_EMISSIVE_COLOR)
    return m.pronto()


def material_lamina():
    """O aço das obras: dobras no metal e um brilho que respira. O jogo escolhe as cores de cada lâmina."""
    m = Material("lamina")
    cor = m.no("VectorParameter", parameter_name="Cor", default_value=unreal.LinearColor(.5, .55, .63, 1))
    veio = m.no("VectorParameter", parameter_name="Veio", default_value=unreal.LinearColor(.25, .27, .32, 1))
    brilho = m.no("VectorParameter", parameter_name="Brilho", default_value=unreal.LinearColor(.4, .7, 1, 1))
    desenho = m.no("ScalarParameter", parameter_name="Desenho", default_value=6.0)
    forca = m.no("ScalarParameter", parameter_name="Forca", default_value=0.0)
    uv = m.no("TextureCoordinate")
    u = m.ligar(uv, m.no("ComponentMask", r=True, g=False, b=False, a=False), "")
    v = m.ligar(uv, m.no("ComponentMask", r=False, g=True, b=False, a=False), "")
    # linhas que correm a lâmina e ondulam, como as dobras de um aço trabalhado
    ondula = m.ligar(m.conta("Add", u, m.conta("Multiply", v, m.numero(2.3))), m.no("Sine", period=1.0), "")
    fase = m.conta("Add", m.conta("Multiply", v, desenho), m.conta("Multiply", ondula, m.numero(.35)))
    dobra = m.conta("Add", m.conta("Multiply", m.ligar(fase, m.no("Sine", period=1.0), ""), m.numero(.5)), m.numero(.5))
    tom = m.no("LinearInterpolate")
    m.ligar(veio, tom, "A")
    m.ligar(cor, tom, "B")
    m.ligar(dobra, tom, "Alpha")
    m.sair(tom, P.MP_BASE_COLOR)
    m.sair(m.no("ScalarParameter", parameter_name="Aspereza", default_value=.4), P.MP_ROUGHNESS)
    m.sair(m.numero(.55), P.MP_METALLIC)
    # o brilho mora nos veios e na borda, e respira devagar
    folego = m.conta("Add", m.conta("Multiply", m.ligar(m.conta("Add", m.conta("Multiply", m.no("Time"), m.numero(.3)), v), m.no("Sine", period=1.0), ""), m.numero(.3)), m.numero(.7))
    onde = m.conta("Add", m.ligar(dobra, m.no("OneMinus"), ""), m.no("Fresnel"))
    m.sair(m.conta("Multiply", m.conta("Multiply", brilho, forca), m.conta("Multiply", onde, folego)), P.MP_EMISSIVE_COLOR)
    return m.pronto()


def material_guarnicao():
    m = Material("guarnicao")
    m.sair(m.no("VectorParameter", parameter_name="Cor", default_value=unreal.LinearColor(.5, .33, .1, 1)), P.MP_BASE_COLOR)
    m.sair(m.numero(.42), P.MP_ROUGHNESS)
    m.sair(m.numero(.6), P.MP_METALLIC)
    return m.pronto()


def material_runa():
    m = Material("runa")
    m.m.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_UNLIT)
    brilho = m.no("VectorParameter", parameter_name="Brilho", default_value=unreal.LinearColor(.45, .75, 1, 1))
    m.sair(m.conta("Multiply", brilho, m.no("ScalarParameter", parameter_name="Forca", default_value=3.0)), P.MP_EMISSIVE_COLOR)
    return m.pronto()


def material_pano():
    """O pano de capas e capuzes: o jogo escolhe a cor de cada caminho."""
    m = Material("pano")
    cor = m.no("VectorParameter", parameter_name="Cor", default_value=unreal.LinearColor(.16, .03, .02, 1))
    m.sair(cor, P.MP_BASE_COLOR)
    m.sair(m.numero(.93), P.MP_ROUGHNESS)
    m.sair(m.numero(.15), P.MP_SPECULAR)
    return m.pronto()


TINTAS_DE_LAMINA = {"lamina": material_lamina, "guarnicao": material_guarnicao, "runa": material_runa, "pano": material_pano}


def tintas_de_lamina():
    """{nome: material}, criando só as que ainda não existem."""
    prontas = {}
    for nome, f in TINTAS_DE_LAMINA.items():
        caminho = f"{PASTA}/Materiais/M_{nome}"
        prontas[nome] = unreal.load_asset(caminho) if biblio.does_asset_exist(caminho) else tentar(f"tinta {nome}", f)
    return {k: v for k, v in prontas.items() if v}


def material_agua():
    """Água parada, escura no fundo e espelhada por cima, com uma ondulação lenta."""
    m = Material("agua")
    m.sair(m.cor(.012, .050, .055), P.MP_BASE_COLOR)
    m.sair(m.numero(.07), P.MP_ROUGHNESS)
    m.sair(m.numero(.6), P.MP_SPECULAR)
    return m.pronto()


def material_de_solto(m, cena):
    """O material de uma peça avulsa, quando o mundo montado ainda não o tem."""
    if m in cena["luzes"]:
        return material_luz(m, *cena["luzes"][m])
    if m == "agua":
        return material_agua()
    pintura = ORIGEM / "Texturas" / f"{m}.jpg"
    if pintura.exists():
        tex = do_tipo(importar(pintura, f"{PASTA}/Texturas"), unreal.Texture2D)[0]
        grao = f"{PASTA}/Texturas/detalhe"
        return material_textura(m, tex, unreal.load_asset(grao) if biblio.does_asset_exist(grao) else None, 410.0)
    return material_liso(m, *cena["lisas"][m])


def efeitos():
    """Sons e tintas dos golpes."""
    for nome, cor, forca in (("faisca_ouro", (1, .62, .2), 28), ("faisca_fogo", (1, .3, .05), 40), ("faisca_azul", (.25, .6, 1), 26), ("ameaca", (1, .1, .03), 16)):
        tentar(f"tinta {nome}", material_luz, nome, *cor, forca)
    tentar("tinta do clarão", material_clarao)
    for arq in sorted((ORIGEM / "Sons").glob("*.wav")):
        if not tentar(f"som {arq.stem}", importar, arq, f"{PASTA}/Sons"):
            avisos.append(f"o som {arq.name} não entrou")


def material_liso(nome, r, g, b):
    m = Material(nome)
    m.sair(m.cor(r, g, b), P.MP_BASE_COLOR)
    m.sair(m.numero(.85), P.MP_ROUGHNESS)
    return m.pronto()


# ------------------------------------------------------------ atores
def por(classe, nome, onde=None, giro=None):
    a = unreal.get_editor_subsystem(unreal.EditorActorSubsystem).spawn_actor_from_class(classe, onde or unreal.Vector(0, 0, 0), giro or unreal.Rotator(0, 0, 0))
    a.set_actor_label(nome)
    return a


def ajuste_de_eixos(malha, esperado):
    """O marcador diz como o Unreal trouxe os eixos e a escala do FBX; a cena toda recebe a mesma correção."""
    c = malha.get_bounds().get_editor_property("origin")
    alvo = lugar(esperado)
    escala = alvo.length() / max(c.length(), 1e-6)
    for rol in (0, 90, -90, 180):
        for giro in (0, 90, 180, -90):
            r = unreal.Rotator(roll=rol, pitch=0, yaw=giro)
            if (unreal.MathLibrary.greater_greater_vector_rotator(c, r) * escala - alvo).length() < alvo.length() * .03:
                return r, escala
    raise RuntimeError(f"o FBX chegou com eixos que eu não esperava (marcador em {c}). Me mande esta linha.")


def luz_ponto(nome, onde, cor, candelas, alcance, volume=2.0):
    a = por(unreal.PointLight, nome, lugar(onde))
    c = a.get_editor_property("point_light_component")
    c.set_mobility(unreal.ComponentMobility.MOVABLE)
    c.set_intensity_units(unreal.LightUnits.CANDELAS)
    c.set_intensity(candelas)
    c.set_light_color(unreal.LinearColor(*cor, 1))
    c.set_attenuation_radius(alcance * 100)
    c.set_volumetric_scattering_intensity(volume)


def ceu_e_luz():
    sol = por(unreal.DirectionalLight, "Sol", unreal.Vector(0, 0, 3000), unreal.Rotator(roll=0, pitch=SOL_ALTURA, yaw=SOL_LADO))
    c = sol.get_component_by_class(unreal.DirectionalLightComponent)
    c.set_mobility(unreal.ComponentMobility.MOVABLE)
    c.set_atmosphere_sun_light(True)
    c.set_intensity(SOL_FORCA)
    c.set_light_color(unreal.LinearColor(1, .84, .62, 1))
    c.set_volumetric_scattering_intensity(1.6)
    c.set_enable_light_shaft_bloom(True)
    por(unreal.SkyAtmosphere, "Atmosfera")
    ceu = por(unreal.SkyLight, "Luz do ceu").get_component_by_class(unreal.SkyLightComponent)
    ceu.set_mobility(unreal.ComponentMobility.MOVABLE)
    ceu.set_real_time_capture(True)
    tentar("nuvens", por, unreal.VolumetricCloud, "Nuvens")


def nevoa():
    c = por(unreal.ExponentialHeightFog, "Nevoa").get_component_by_class(unreal.ExponentialHeightFogComponent)
    c.set_fog_density(NEVOA)
    c.set_fog_height_falloff(.12)
    c.set_volumetric_fog(True)
    c.set_volumetric_fog_distance(9000)
    c.set_volumetric_fog_scattering_distribution(.55)


def acabamento():
    v = por(unreal.PostProcessVolume, "Acabamento")
    v.set_editor_property("unbound", True)
    s = v.get_editor_property("settings")
    for k, valor in dict(auto_exposure_bias=EXPOSICAO, bloom_intensity=.8, vignette_intensity=.35, color_saturation=unreal.Vector4(.94, .94, .94, 1),
                         lumen_ray_lighting_mode=unreal.LumenRayLightingModeOverride.HIT_LIGHTING).items():
        s.set_editor_property("override_" + k, True)
        s.set_editor_property(k, valor)
    v.set_editor_property("settings", s)


def achar_fbx(*pedacos):
    if not ARTES.is_dir():
        return []
    return sorted((p for p in ARTES.rglob("*") if p.suffix.lower() == ".fbx" and any(x in p.stem.lower() for x in pedacos)), key=lambda p: len(p.name))


def boneco(nome, arquivo, anims_fora=()):
    """Importa o boneco e as animações; quem o põe no mundo é o jogo."""
    malhas = do_tipo(importar(arquivo, f"{PASTA}/Bonecos/{nome}", opcoes_boneco()), unreal.SkeletalMesh)
    if not malhas:
        raise RuntimeError(f"{arquivo.name} não trouxe um boneco com esqueleto")
    for f in anims_fora:
        importar(f, f"{PASTA}/Bonecos/{nome}/Anims", opcoes_boneco(malhas[0].get_editor_property("skeleton")))
    if not da_pasta(f"{PASTA}/Bonecos/{nome}", unreal.AnimSequence):
        avisos.append(f"{nome}: entrou sem animações")


def pele_do_cavaleiro():
    """O FBX do KayKit não leva a textura junto: ela é o knight_texture.png da mesma pasta."""
    arq = next(iter(sorted(ARTES.rglob("knight_texture.png"))), None)
    if not arq:
        raise RuntimeError(f"não achei knight_texture.png em {ARTES}")
    return material_textura("cavaleiro", do_tipo(importar(arq, f"{PASTA}/Texturas"), unreal.Texture2D)[0])


def bonecos():
    lobo = achar_fbx("wolf", "lobo")
    if lobo:
        tentar("cor do lobo", material_liso, "pelo_cinza", .2, .24, .31)
        tentar("lobo", boneco, "Lobo", lobo[0])
    else:
        avisos.append(f"lobo: não achei um arquivo Wolf.fbx em {ARTES}")
    cav = achar_fbx("knight", "cavaleiro")
    if not cav:
        avisos.append(f"cavaleiro: não achei um arquivo Knight.fbx em {ARTES}")
        return
    tentar("textura do cavaleiro", pele_do_cavaleiro)
    anims = [achar_fbx(a)[:1] for a in ANIMACOES]
    avisos.extend(f"animações: não achei {a}.fbx em {ARTES}" for a, f in zip(ANIMACOES, anims) if not f)
    tentar("cavaleiro", boneco, "Cavaleiro", cav[0], [f[0] for f in anims if f])
    espada = achar_fbx("sword_1handed")
    if espada:
        tentar("espada", importar, espada[0], f"{PASTA}/Bonecos/Espada", opcoes_malha())
    tentar("Mestra da Guilda", mestra)


def fase_limpa():
    fases = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
    if not biblio.does_asset_exist(FASE):
        if not fases.new_level(FASE):
            raise RuntimeError("não consegui criar a fase")
        return fases
    fases.load_level(FASE)
    atores = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    for a in atores.get_all_level_actors():
        if not isinstance(a, unreal.WorldSettings) and type(a) is not unreal.Brush:   # o volume de acabamento também é um Brush
            atores.destroy_actor(a)
    return fases


def montar():
    avisos.clear()
    try:
        _montar()
        texto = "Mundo montado. Com o servidor ligado (py servidor.py), aperte Play (Alt+P).\n\nFoto: menu Cardinal > Tirar foto, quando o aviso de shaders no canto sumir."
        if avisos:
            texto += "\n\nFicou faltando:\n- " + "\n- ".join(avisos)
    except Exception as e:
        texto = f"O mundo não terminou de montar: {e}\n\nMe mande o arquivo Saved/cardinal.txt."
        avisos.append(traceback.format_exc())
        unreal.log_error(traceback.format_exc())
    (PROJETO / "Saved").mkdir(exist_ok=True)
    (PROJETO / "Saved" / "cardinal.txt").write_text(unreal.SystemLibrary.get_engine_version() + "\n" + texto + "\n\n" + "\n".join(avisos), encoding="utf-8")
    unreal.EditorDialog.show_message("Cardinal", texto, unreal.AppMsgType.OK)


def _montar():
    cena = json.loads((ORIGEM / "cena.json").read_text(encoding="utf-8"))
    # o importador clássico de FBX respeita as opções acima à risca
    unreal.SystemLibrary.execute_console_command(None, "Interchange.FeatureFlags.Import.FBX 0")
    fases = fase_limpa()
    with unreal.ScopedSlowTask(len(cena["pecas"]) + 4, "Montando Veldrava...") as barra:
        barra.make_dialog(False)
        barra.enter_progress_frame(1, "Texturas e materiais")
        mats = {"janela": material_luz("janela", 1, .5, .15, 14), "brasa": material_luz("brasa", 1, .22, .03, 45), "anel_de_alvo": material_luz("anel_de_alvo", 1, .6, .12, 9)}
        mats.update(tintas_de_lamina())
        mats["agua"] = material_agua()
        mats.update({n: material_luz(n, *c) for n, c in cena["luzes"].items()})
        for nome, (r, g, b) in cena["lisas"].items():
            mats[nome] = material_liso(nome, r, g, b)
        grao = do_tipo(importar(ORIGEM / "Texturas" / "detalhe.png", f"{PASTA}/Texturas"), unreal.Texture2D)[0]
        for arq in sorted((ORIGEM / "Texturas").iterdir()):
            if arq.stem != "detalhe" and arq.suffix in (".png", ".jpg"):
                tex = do_tipo(importar(arq, f"{PASTA}/Texturas"), unreal.Texture2D)
                if not tex:
                    raise RuntimeError(f"a textura {arq.name} não entrou")
                mats[arq.stem] = material_textura(arq.stem, tex[0], grao if arq.stem in ("terreno", "terras") else None, 410.0 if arq.stem == "terras" else 64.0)
        tentar("copa que se abre", copa_aberta)
        malhas = {}
        for nome in cena["pecas"]:
            barra.enter_progress_frame(1, f"Modelo: {nome}")
            m = do_tipo(importar(ORIGEM / "Modelos" / f"{nome}.fbx", f"{PASTA}/Modelos", opcoes_malha()), unreal.StaticMesh)
            if not m:
                raise RuntimeError(f"o modelo {nome}.fbx não entrou")
            malhas[nome] = m[0]
        barra.enter_progress_frame(1, "Luz, névoa e céu")
        giro, escala = ajuste_de_eixos(malhas["marcador"], cena["marcador"])
        if abs(escala - 1) > .02 or max(abs(giro.roll), abs(giro.yaw)) > 1:
            avisos.append(f"os modelos vieram com giro {giro} e escala {escala:.3f}: coelho e javali podem sair tortos")
        for nome, malha in malhas.items():
            if nome == "marcador":
                continue
            pintar_malha(nome, malha, mats, cena["pecas"][nome]["materiais"])
            if nome in cena["soltos"]:
                continue
            a = por(unreal.StaticMeshActor, nome, None, giro)
            a.set_editor_property("tags", ["Chao", "Solido"] if nome == "terreno" else ["Solido"] if nome in SOLIDOS else [])
            a.set_actor_scale3d(unreal.Vector(escala, escala, escala))
            c = a.get_editor_property("static_mesh_component")
            c.set_static_mesh(malha)
            if nome not in SOLIDOS:
                c.set_collision_enabled(unreal.CollisionEnabled.NO_COLLISION)
            if nome == "brasas":
                c.set_cast_shadow(False)
        ceu_e_luz()
        tentar("névoa", nevoa)
        tentar("acabamento", acabamento)
        tentar("luz da porta", luz_ponto, "Brasa da Porta", cena["fresta"], (1, .28, .06), 260, 26, 4.0)
        tentar("luz do lampião", luz_ponto, "Lampiao", cena["lampiao"], (1, .55, .2), 30, 9)
        tentar("luz da janela", luz_ponto, "Janela", cena["janela"], (1, .55, .2), 6, 9)     # fica colada na parede: pouco já ilumina
        efeitos()
        icones()
        barra.enter_progress_frame(1, "Lobo e cavaleiro")
        bonecos()
        barra.enter_progress_frame(1, "Câmera")
        onde, olhar = lugar(cena["camera"]), lugar(cena["olhar"])
        vista = unreal.MathLibrary.find_look_at_rotation(onde, olhar)
        cam = por(unreal.CameraActor, "Camera da foto", onde, vista)
        cam.get_editor_property("camera_component").set_field_of_view(62)
        por(unreal.PlayerStart, "Inicio", onde + unreal.Vector(0, 0, 100), unreal.Rotator(roll=0, pitch=0, yaw=vista.yaw))
        unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).set_level_viewport_camera_info(onde, vista)
    biblio.save_directory(PASTA, only_if_is_dirty=True, recursive=True)
    fases.save_current_level()


def consertar():
    """Acerta projetos montados antes de uma correção, sem precisar montar o mundo de novo."""
    for nome in DE_ESQUELETO:
        m = unreal.load_asset(f"{PASTA}/Materiais/{nome}") if biblio.does_asset_exist(f"{PASTA}/Materiais/{nome}") else None
        if m and not mel.has_material_usage(m, unreal.MaterialUsage.MATUSAGE_SKELETAL_MESH):
            mel.set_material_usage(m, unreal.MaterialUsage.MATUSAGE_SKELETAL_MESH)
            mel.recompile_material(m)
            biblio.save_asset(f"{PASTA}/Materiais/{nome}")
            unreal.log(f"Cardinal: {nome} agora serve para modelos com esqueleto")
    for nome in DE_INSTANCIA_DAS_TERRAS:
        m = unreal.load_asset(f"{PASTA}/Materiais/{nome}") if biblio.does_asset_exist(f"{PASTA}/Materiais/{nome}") else None
        if m and not mel.has_material_usage(m, unreal.MaterialUsage.MATUSAGE_INSTANCED_STATIC_MESHES):
            mel.set_material_usage(m, unreal.MaterialUsage.MATUSAGE_INSTANCED_STATIC_MESHES)
            mel.recompile_material(m)
            biblio.save_asset(f"{PASTA}/Materiais/{nome}")
            unreal.log(f"Cardinal: {nome} agora serve para muitas cópias")
    avisos.clear()
    cena = json.loads((ORIGEM / "cena.json").read_text(encoding="utf-8"))
    tarefas = []
    if faltam_efeitos():
        tarefas.append(("sons e efeitos", efeitos, ()))
    if any(not biblio.does_asset_exist(f"{PASTA}/Icones/{a.stem}") for a in (ORIGEM / "Icones").glob("*.png")):
        tarefas.append(("ícones", icones, ()))
    tarefas += [(f"modelo {n}", modelo_solto, (n, cena)) for n in cena["soltos"] if not biblio.does_asset_exist(f"{PASTA}/Modelos/{n}")]
    if biblio.does_asset_exist(f"{PASTA}/Texturas/folhas") and not biblio.does_asset_exist(f"{PASTA}/Materiais/M_copa_aberta"):
        tarefas.append(("copa que se abre", copa_aberta, ()))
    if achar_fbx("mage") and not biblio.does_asset_exist(f"{PASTA}/Bonecos/Mestra/Mage"):
        tarefas.append(("Mestra da Guilda", mestra, ()))
    if not tarefas:
        return
    unreal.SystemLibrary.execute_console_command(None, "Interchange.FeatureFlags.Import.FBX 0")
    for nome, f, a in tarefas:
        tentar(nome, f, *a)
    biblio.save_directory(PASTA, only_if_is_dirty=True, recursive=True)
    unreal.log("Cardinal: novidades importadas: " + ", ".join(t[0] for t in tarefas) + ("; avisos: " + "; ".join(avisos) if avisos else ""))


def icones():
    """Desenhos da interface: sem compressão, sem perder nitidez e sempre carregados."""
    for arq in sorted((ORIGEM / "Icones").glob("*.png")):
        t = do_tipo(tentar(f"ícone {arq.stem}", importar, arq, f"{PASTA}/Icones") or [], unreal.Texture2D)
        if not t:
            avisos.append(f"o ícone {arq.name} não entrou")
            continue
        for k, v in (("compression_settings", unreal.TextureCompressionSettings.TC_EDITOR_ICON), ("lod_group", unreal.TextureGroup.TEXTUREGROUP_UI), ("never_stream", True)):
            tentar(f"ajuste {k} de {arq.stem}", t[0].set_editor_property, k, v)


def mestra():
    """A Mestra da Guilda é a maga do mesmo pacote do cavaleiro: mesmo esqueleto, mesmas animações."""
    arq, pele = achar_fbx("mage"), next(iter(sorted(ARTES.rglob("mage_texture.png"))), None)
    if not arq or not pele:
        avisos.append(f"Mestra da Guilda: não achei Mage.fbx e mage_texture.png em {ARTES}; o cavaleiro fica no lugar dela")
        return
    cavaleiro = unreal.load_asset(f"{PASTA}/Bonecos/Cavaleiro/Knight")
    if not cavaleiro:
        raise RuntimeError("o cavaleiro precisa entrar antes")
    material_textura("mestra", do_tipo(importar(pele, f"{PASTA}/Texturas"), unreal.Texture2D)[0])
    o = opcoes_boneco()
    o.set_editor_property("skeleton", cavaleiro.get_editor_property("skeleton"))
    o.set_editor_property("import_animations", False)
    if not do_tipo(importar(arq[0], f"{PASTA}/Bonecos/Mestra", o), unreal.SkeletalMesh):
        raise RuntimeError("o modelo não entrou")


def pintar_malha(nome, malha, mats, esperados):
    slots = [str(s.get_editor_property("material_slot_name")) for s in malha.get_editor_property("static_materials")]
    for i, slot in enumerate(slots):
        qual = slot if slot in mats else esperados[i] if len(slots) == len(esperados) else None
        if qual:
            malha.set_material(i, mats[qual])
        else:
            avisos.append(f"{nome}: não reconheci o material '{slot}'")


def modelo_solto(nome, cena):
    """Um modelo que o jogo cria na hora, importado num mundo que já estava montado."""
    usados = cena["pecas"][nome]["materiais"]
    mats = tintas_de_lamina() if set(usados) & set(TINTAS_DE_LAMINA) else {}
    for m in usados:
        if m in mats:
            continue
        caminho = f"{PASTA}/Materiais/M_{m}"
        mats[m] = unreal.load_asset(caminho) if biblio.does_asset_exist(caminho) else material_de_solto(m, cena)
    malha = do_tipo(importar(ORIGEM / "Modelos" / f"{nome}.fbx", f"{PASTA}/Modelos", opcoes_malha()), unreal.StaticMesh)
    if not malha:
        raise RuntimeError(f"o modelo {nome}.fbx não entrou")
    pintar_malha(nome, malha[0], mats, usados)


def faltam_efeitos():
    nomes = [f"{PASTA}/Sons/{a.stem}" for a in (ORIGEM / "Sons").glob("*.wav")]
    nomes += [f"{PASTA}/Materiais/M_{n}" for n in ("faisca_ouro", "faisca_fogo", "faisca_azul", "ameaca", "clarao")]
    return [n for n in nomes if not biblio.does_asset_exist(n)]


def foto():
    cams = [a for a in unreal.get_editor_subsystem(unreal.EditorActorSubsystem).get_all_level_actors() if isinstance(a, unreal.CameraActor)]
    if not cams:
        unreal.EditorDialog.show_message("Cardinal", "Monte o mundo primeiro.", unreal.AppMsgType.OK)
        return
    unreal.AutomationLibrary.take_high_res_screenshot(2560, 1440, "veldrava.png", cams[0])
    unreal.log("Cardinal: foto em Saved/Screenshots/WindowsEditor/veldrava.png")


if __name__ == "__main__":
    montar()
