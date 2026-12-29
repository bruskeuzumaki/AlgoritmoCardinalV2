// Conversa com o servidor do Algoritmo Cardinal (python3 servidor.py) por HTTP + JSON.
// O servidor decide tudo; este cliente só manda o que o jogador quis fazer e desenha o retrato que volta.
using System;
using System.Collections;
using System.Globalization;
using System.Text;
using UnityEngine;
using UnityEngine.Networking;

namespace Cardinal
{
    public class ClienteCardinal : MonoBehaviour
    {
        [Tooltip("Endereço do servidor. Rode 'python3 servidor.py' na pasta do repositório.")]
        public string servidor = "http://127.0.0.1:8765";

        public IEnumerator Post(string rota, string json, Action<string> ok, Action<string> falha)
        {
            using (var req = new UnityWebRequest(servidor + rota, "POST"))
            {
                req.uploadHandler = new UploadHandlerRaw(Encoding.UTF8.GetBytes(json));
                req.downloadHandler = new DownloadHandlerBuffer();
                req.SetRequestHeader("Content-Type", "application/json");
                req.timeout = 5;
                yield return req.SendWebRequest();
                string corpo = req.downloadHandler != null ? req.downloadHandler.text : "";
                if (req.result == UnityWebRequest.Result.Success)
                {
                    ok?.Invoke(corpo);
                }
                else
                {
                    string msg = req.error;
                    try
                    {
                        var e = JsonUtility.FromJson<Erro>(corpo);
                        if (e != null && !string.IsNullOrEmpty(e.erro)) msg = e.erro;
                    }
                    catch (Exception) { }
                    falha?.Invoke(msg);
                }
            }
        }

        public IEnumerator Get(string rota, Action<string> ok, Action<string> falha)
        {
            using (var req = UnityWebRequest.Get(servidor + rota))
            {
                req.timeout = 5;
                yield return req.SendWebRequest();
                if (req.result == UnityWebRequest.Result.Success) ok?.Invoke(req.downloadHandler.text);
                else falha?.Invoke(req.error);
            }
        }

        public static string Num(float v) { return v.ToString("0.####", CultureInfo.InvariantCulture); }

        public static string Texto(string s) { return "\"" + s.Replace("\\", "\\\\").Replace("\"", "\\\"") + "\""; }
    }
}
