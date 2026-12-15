// Efeitos de combate: clarão no acerto, faíscas, morte animada (encolhe e afunda) e o anel do alvo pulsando.
using System.Collections;
using UnityEngine;

namespace Cardinal
{
    public class Efeitos : MonoBehaviour
    {
        static Efeitos eu;
        static Material materialDeParticula;
        static readonly int CorBase = Shader.PropertyToID("_BaseColor");
        static readonly int Cor = Shader.PropertyToID("_Color");

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.SubsystemRegistration)]
        static void Reiniciar() { eu = null; materialDeParticula = null; }

        static Efeitos Eu
        {
            get
            {
                if (eu == null) eu = new GameObject("Efeitos").AddComponent<Efeitos>();
                return eu;
            }
        }

        // clarão branco rápido em todos os renderizadores do objeto
        public static void Clarao(Transform t, Color cor)
        {
            if (t != null && t.gameObject.activeInHierarchy) Eu.StartCoroutine(Eu.FazerClarao(t, cor));
        }

        IEnumerator FazerClarao(Transform t, Color cor)
        {
            var rs = t.GetComponentsInChildren<Renderer>();
            var bloco = new MaterialPropertyBlock();
            bloco.SetColor(CorBase, cor);
            bloco.SetColor(Cor, cor);
            foreach (var r in rs) if (r != null && !(r is ParticleSystemRenderer)) r.SetPropertyBlock(bloco);
            yield return new WaitForSeconds(0.08f);
            foreach (var r in rs) if (r != null) r.SetPropertyBlock(null);
        }

        public static void Faiscas(Vector3 onde, Color cor, int quantas)
        {
            var go = new GameObject("Faiscas");
            go.transform.position = onde;
            var ps = go.AddComponent<ParticleSystem>();
            ps.Stop(true, ParticleSystemStopBehavior.StopEmittingAndClear);
            var main = ps.main;
            main.duration = 0.3f;
            main.loop = false;
            main.startLifetime = new ParticleSystem.MinMaxCurve(0.25f, 0.6f);
            main.startSpeed = new ParticleSystem.MinMaxCurve(2f, 6f);
            main.startSize = new ParticleSystem.MinMaxCurve(0.05f, 0.14f);
            main.startColor = cor;
            main.gravityModifier = 1.2f;
            main.simulationSpace = ParticleSystemSimulationSpace.World;
            var em = ps.emission;
            em.rateOverTime = 0f;
            em.SetBursts(new[] { new ParticleSystem.Burst(0f, (short)quantas) });
            var forma = ps.shape;
            forma.shapeType = ParticleSystemShapeType.Sphere;
            forma.radius = 0.2f;
            var rend = go.GetComponent<ParticleSystemRenderer>();
            rend.material = MaterialDeParticula();
            ps.Play();
            Destroy(go, 1.5f);
        }

        static Material MaterialDeParticula()
        {
            if (materialDeParticula != null) return materialDeParticula;
            var sh = Shader.Find("Universal Render Pipeline/Particles/Unlit");
            if (sh == null) sh = Shader.Find("Sprites/Default");
            materialDeParticula = new Material(sh);
            if (Visual.Brilho != null) materialDeParticula.mainTexture = Visual.Brilho.texture;
            // partículas aditivas e transparentes no URP
            if (materialDeParticula.HasProperty("_Surface")) materialDeParticula.SetFloat("_Surface", 1f);
            if (materialDeParticula.HasProperty("_Blend")) materialDeParticula.SetFloat("_Blend", 2f);
            materialDeParticula.SetOverrideTag("RenderType", "Transparent");
            materialDeParticula.SetInt("_SrcBlend", (int)UnityEngine.Rendering.BlendMode.SrcAlpha);
            materialDeParticula.SetInt("_DstBlend", (int)UnityEngine.Rendering.BlendMode.One);
            materialDeParticula.SetInt("_ZWrite", 0);
            materialDeParticula.EnableKeyword("_SURFACE_TYPE_TRANSPARENT");
            materialDeParticula.renderQueue = 3000;
            return materialDeParticula;
        }

        // a criatura caiu: tomba, encolhe e afunda; depois some (quem reativa é o cliente da zona)
        public static void Morte(Transform t)
        {
            if (t != null && t.gameObject.activeInHierarchy) Eu.StartCoroutine(Eu.FazerMorte(t));
        }

        IEnumerator FazerMorte(Transform t)
        {
            Vector3 escala = t.localScale, pos = t.position;
            Quaternion rot = t.rotation, tombado = rot * Quaternion.Euler(0, 0, 80);
            for (float k = 0f; k < 1f && t != null; k += Time.deltaTime / 0.7f)
            {
                t.rotation = Quaternion.Slerp(rot, tombado, Mathf.Min(1f, k * 2f));
                t.localScale = escala * Mathf.Lerp(1f, 0.6f, k);
                t.position = pos + Vector3.down * Mathf.Lerp(0f, 0.6f, k * k);
                yield return null;
            }
            if (t == null) yield break;
            t.gameObject.SetActive(false);
            t.localScale = escala;
            t.rotation = rot;
            t.position = pos;
        }
    }
}
