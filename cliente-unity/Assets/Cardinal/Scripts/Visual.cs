// Arte gerada por código: molduras arredondadas, círculo, brilho e um ícone por habilidade.
// Sem arquivos de imagem: tudo é desenhado em texturas na primeira vez que é pedido. Quando houver arte de verdade,
// basta trocar estes sprites.
using System.Collections.Generic;
using UnityEngine;

namespace Cardinal
{
    public static class Visual
    {
        static Sprite painel, circulo, brilho, branco;
        static readonly Dictionary<string, Sprite> icones = new Dictionary<string, Sprite>();

        // O editor novo do Unity não recarrega os scripts a cada Play: o que é estático precisa ser limpo à mão.
        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.SubsystemRegistration)]
        static void Reiniciar()
        {
            painel = circulo = brilho = branco = null;
            icones.Clear();
        }

        // retângulo arredondado branco (fatiado: os cantos não esticam)
        public static Sprite Painel
        {
            get
            {
                if (painel != null) return painel;
                const int n = 48, r = 14;
                var tex = Nova(n);
                for (int y = 0; y < n; y++)
                    for (int x = 0; x < n; x++)
                    {
                        float dx = Mathf.Max(Mathf.Max(r - x - 0.5f, x + 0.5f - (n - r)), 0f);
                        float dy = Mathf.Max(Mathf.Max(r - y - 0.5f, y + 0.5f - (n - r)), 0f);
                        float d = Mathf.Sqrt(dx * dx + dy * dy) - r;
                        tex.SetPixel(x, y, new Color(1, 1, 1, Mathf.Clamp01(0.5f - d)));
                    }
                tex.Apply();
                painel = Sprite.Create(tex, new Rect(0, 0, n, n), new Vector2(0.5f, 0.5f), 100f, 0, SpriteMeshType.FullRect, new Vector4(r, r, r, r));
                return painel;
            }
        }

        public static Sprite Circulo
        {
            get
            {
                if (circulo != null) return circulo;
                const int n = 128;
                var tex = Nova(n);
                for (int y = 0; y < n; y++)
                    for (int x = 0; x < n; x++)
                    {
                        float d = Vector2.Distance(new Vector2(x + 0.5f, y + 0.5f), new Vector2(n / 2f, n / 2f)) - (n / 2f - 1f);
                        tex.SetPixel(x, y, new Color(1, 1, 1, Mathf.Clamp01(0.5f - d)));
                    }
                tex.Apply();
                circulo = Sprite.Create(tex, new Rect(0, 0, n, n), new Vector2(0.5f, 0.5f));
                return circulo;
            }
        }

        public static Sprite Brilho
        {
            get
            {
                if (brilho != null) return brilho;
                const int n = 64;
                var tex = Nova(n);
                for (int y = 0; y < n; y++)
                    for (int x = 0; x < n; x++)
                    {
                        float d = Vector2.Distance(new Vector2(x + 0.5f, y + 0.5f), new Vector2(n / 2f, n / 2f)) / (n / 2f);
                        float a = Mathf.Clamp01(1f - d);
                        tex.SetPixel(x, y, new Color(1, 1, 1, a * a));
                    }
                tex.Apply();
                brilho = Sprite.Create(tex, new Rect(0, 0, n, n), new Vector2(0.5f, 0.5f));
                return brilho;
            }
        }

        // quadrado branco (para preenchimento radial da recarga)
        public static Sprite Branco
        {
            get
            {
                if (branco != null) return branco;
                var tex = Nova(4);
                for (int y = 0; y < 4; y++) for (int x = 0; x < 4; x++) tex.SetPixel(x, y, Color.white);
                tex.Apply();
                branco = Sprite.Create(tex, new Rect(0, 0, 4, 4), new Vector2(0.5f, 0.5f));
                return branco;
            }
        }

        static Texture2D Nova(int n)
        {
            var t = new Texture2D(n, n, TextureFormat.RGBA32, false);
            t.wrapMode = TextureWrapMode.Clamp;
            t.filterMode = FilterMode.Bilinear;
            return t;
        }

        // ---------------- ícones ----------------
        // Formas em coordenadas 0..1 (y para cima). Cada ícone: fundo com a cor do tipo e um desenho claro.
        struct Forma { public int tipo; public Vector2 a, b, c; public float r; }   // 0 traço, 1 disco, 2 triângulo, 3 anel

        static Forma Traco(float x1, float y1, float x2, float y2, float r) { return new Forma { tipo = 0, a = new Vector2(x1, y1), b = new Vector2(x2, y2), r = r }; }
        static Forma Disco(float x, float y, float r) { return new Forma { tipo = 1, a = new Vector2(x, y), r = r }; }
        static Forma Tri(float x1, float y1, float x2, float y2, float x3, float y3) { return new Forma { tipo = 2, a = new Vector2(x1, y1), b = new Vector2(x2, y2), c = new Vector2(x3, y3) }; }
        static Forma Anel(float x, float y, float r, float esp) { return new Forma { tipo = 3, a = new Vector2(x, y), r = r, b = new Vector2(esp, 0) }; }

        static Forma[] Desenho(string id)
        {
            switch (id)
            {
                case "golpe_firme":
                    return new[] { Traco(0.25f, 0.25f, 0.76f, 0.76f, 0.05f), Traco(0.30f, 0.46f, 0.46f, 0.30f, 0.045f), Traco(0.18f, 0.18f, 0.27f, 0.27f, 0.06f) };
                case "investida":
                    return new[] { Traco(0.18f, 0.5f, 0.66f, 0.5f, 0.06f), Tri(0.62f, 0.3f, 0.86f, 0.5f, 0.62f, 0.7f), Traco(0.14f, 0.34f, 0.38f, 0.34f, 0.03f), Traco(0.14f, 0.66f, 0.38f, 0.66f, 0.03f) };
                case "lamina_ressoante":
                    return new[] { Traco(0.5f, 0.2f, 0.5f, 0.82f, 0.05f), Traco(0.4f, 0.32f, 0.6f, 0.32f, 0.04f),
                                   Traco(0.3f, 0.45f, 0.3f, 0.65f, 0.03f), Traco(0.2f, 0.49f, 0.2f, 0.61f, 0.03f),
                                   Traco(0.7f, 0.45f, 0.7f, 0.65f, 0.03f), Traco(0.8f, 0.49f, 0.8f, 0.61f, 0.03f) };
                case "brasa_na_lamina":
                    return new[] { Disco(0.5f, 0.38f, 0.2f), Tri(0.32f, 0.42f, 0.5f, 0.86f, 0.68f, 0.42f), Tri(0.4f, 0.5f, 0.6f, 0.72f, 0.6f, 0.45f) };
                case "martelo_de_batalha":
                    return new[] { Traco(0.3f, 0.2f, 0.58f, 0.62f, 0.05f), Traco(0.42f, 0.78f, 0.78f, 0.54f, 0.11f) };
                case "couraca_de_ferro":
                    return new[] { Traco(0.3f, 0.7f, 0.7f, 0.7f, 0.09f), Tri(0.21f, 0.7f, 0.79f, 0.7f, 0.5f, 0.13f) };
                case "olhar_do_armeiro":
                    return new[] { Anel(0.5f, 0.5f, 0.26f, 0.05f), Disco(0.5f, 0.5f, 0.1f) };
                case "juramento_de_aco":
                    return new[] { Traco(0.22f, 0.22f, 0.78f, 0.78f, 0.045f), Traco(0.78f, 0.22f, 0.22f, 0.78f, 0.045f),
                                   Traco(0.2f, 0.32f, 0.32f, 0.2f, 0.04f), Traco(0.68f, 0.2f, 0.8f, 0.32f, 0.04f) };
                default:
                    return new[] { Tri(0.5f, 0.82f, 0.18f, 0.5f, 0.82f, 0.5f), Tri(0.5f, 0.18f, 0.18f, 0.5f, 0.82f, 0.5f) };
            }
        }

        static float Distancia(Forma f, Vector2 p)
        {
            switch (f.tipo)
            {
                case 0:
                {
                    Vector2 ab = f.b - f.a;
                    float k = Mathf.Clamp01(Vector2.Dot(p - f.a, ab) / Mathf.Max(1e-6f, ab.sqrMagnitude));
                    return Vector2.Distance(p, f.a + ab * k) - f.r;
                }
                case 1: return Vector2.Distance(p, f.a) - f.r;
                case 3: return Mathf.Abs(Vector2.Distance(p, f.a) - f.r) - f.b.x;
                default:
                {
                    // triângulo: dentro se os três lados concordam; distância aproximada pela borda mais próxima
                    float d1 = Lado(p, f.a, f.b), d2 = Lado(p, f.b, f.c), d3 = Lado(p, f.c, f.a);
                    bool dentro = (d1 >= 0 && d2 >= 0 && d3 >= 0) || (d1 <= 0 && d2 <= 0 && d3 <= 0);
                    float borda = Mathf.Min(Seg(p, f.a, f.b), Mathf.Min(Seg(p, f.b, f.c), Seg(p, f.c, f.a)));
                    return dentro ? -borda : borda;
                }
            }
        }

        static float Lado(Vector2 p, Vector2 a, Vector2 b) { return (b.x - a.x) * (p.y - a.y) - (b.y - a.y) * (p.x - a.x); }
        static float Seg(Vector2 p, Vector2 a, Vector2 b)
        {
            Vector2 ab = b - a;
            float k = Mathf.Clamp01(Vector2.Dot(p - a, ab) / Mathf.Max(1e-6f, ab.sqrMagnitude));
            return Vector2.Distance(p, a + ab * k);
        }

        public static Color CorDoTipo(string tipo)
        {
            if (tipo == "profissao") return new Color32(0x2a, 0x5f, 0x8a, 255);
            if (tipo == "hibrida") return new Color32(0x6a, 0x3a, 0x8a, 255);
            return new Color32(0x8a, 0x34, 0x22, 255);
        }

        public static Sprite Icone(string id, string tipo)
        {
            string chave = id + "|" + tipo;
            Sprite s;
            // 's != null': entre um Play e outro o Unity destrói as texturas, mas o dicionário estático pode sobreviver
            if (icones.TryGetValue(chave, out s) && s != null) return s;
            const int n = 64;
            var tex = Nova(n);
            Color fundo = CorDoTipo(tipo), claro = new Color(1f, 0.95f, 0.85f, 1f);
            var formas = Desenho(id);
            for (int y = 0; y < n; y++)
                for (int x = 0; x < n; x++)
                {
                    var p = new Vector2((x + 0.5f) / n, (y + 0.5f) / n);
                    float centro = Vector2.Distance(p, new Vector2(0.5f, 0.55f));
                    Color c = Color.Lerp(fundo * 1.5f, fundo * 0.55f, Mathf.Clamp01(centro * 1.4f));
                    c.a = 1f;
                    float d = 9f;
                    foreach (var f in formas) d = Mathf.Min(d, Distancia(f, p));
                    float a = Mathf.Clamp01(0.5f - d * n);           // anti-serrilhado de 1 pixel
                    float sombra = Mathf.Clamp01(0.5f - (d - 0.025f) * n) * 0.45f;
                    c = Color.Lerp(c, Color.black, sombra * (1f - a));
                    c = Color.Lerp(c, claro, a);
                    tex.SetPixel(x, y, c);
                }
            tex.Apply();
            s = Sprite.Create(tex, new Rect(0, 0, n, n), new Vector2(0.5f, 0.5f));
            icones[chave] = s;
            return s;
        }
    }
}
