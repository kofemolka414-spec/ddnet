import re, io

def rd(p): return io.open(p, encoding="utf-8", errors="surrogateescape").read()
def wr(p, s): io.open(p, "w", encoding="utf-8", errors="surrogateescape").write(s)

# --- конфиг ---
cfg = "src/engine/shared/config_variables.h"
s = rd(cfg)
if "ClAimEnable" not in s:
    macros = """
MACRO_CONFIG_INT(ClAimEnable, cl_aim_enable, 0, 0, 1, CFGFLAG_CLIENT, "Aim")
MACRO_CONFIG_INT(ClAimMode, cl_aim_mode, 1, 0, 3, CFGFLAG_CLIENT, "0 off 1 fire 2 alw 3 hook")
MACRO_CONFIG_INT(ClAimFov, cl_aim_fov, 350, 50, 900, CFGFLAG_CLIENT, "FOV")
MACRO_CONFIG_INT(ClAimSmooth, cl_aim_smooth, 35, 1, 100, CFGFLAG_CLIENT, "Smooth")
MACRO_CONFIG_INT(ClAimPredict, cl_aim_predict, 60, 0, 200, CFGFLAG_CLIENT, "Predict")
MACRO_CONFIG_INT(ClAimTeam, cl_aim_team, 0, 0, 1, CFGFLAG_CLIENT, "Aim team")
"""
    i = s.rfind("#endif")
    wr(cfg, s[:i] + macros + s[i:])

# --- заголовок ---
h = "src/game/client/components/controls.h"
s = rd(h)
if "ApplyAim" not in s:
    i = s.find("class CControls")
    i = s.find("{", i) + 1
    s = s[:i] + "\n\tvoid ApplyAim();\n\tvec2 m_AimTarget = vec2(0.0f, 0.0f);\n" + s[i:]
    wr(h, s)

# --- вызов + реализация ---
c = "src/game/client/components/controls.cpp"
s = rd(c)
if "ApplyAim();" not in s:
    i = s.find("void CControls::snap_input()")
    j = s.find("m_pClient->OnPredict();", i)
    s = s[:j] + "ApplyAim();\n\t" + s[j:]
    s += """
void CControls::ApplyAim()
{
 if(!g_Config.m_ClAimEnable || !m_pClient->m_Snap.m_pLocalCharacter)
  return;
 const bool Firing = m_aInputs[m_CurrentInput].m_Input.m_Fire;
 const bool HookMode = g_Config.m_ClAimMode == 3;
 if(!(g_Config.m_ClAimMode == 2 || HookMode || (g_Config.m_ClAimMode == 1 && Firing)))
  return;

 const int LocalID = m_pClient->m_Snap.m_LocalClientID;
 const int OwnTeam = m_pClient->m_aClients[LocalID].m_Team;
 const vec2 Own = m_pClient->m_LocalCharacterPos;
 vec2 Best(0.0f, 0.0f), BestVel(0.0f, 0.0f);
 float BestDist = (float)g_Config.m_ClAimFov;
 bool Found = false;

 for(int i = 0; i < MAX_CLIENTS; i++)
 {
  if(i == LocalID || !m_pClient->m_Snap.m_aCharacters[i].m_Active)
   continue;
  if(!g_Config.m_ClAimTeam && OwnTeam == TEAM_GAME && m_pClient->m_aClients[i].m_Team == OwnTeam)
   continue;
  const vec2 Pos = m_pClient->m_aClients[i].m_RenderPos;
  const float Dist = distance(Pos, Own);
  if(Dist < BestDist)
  {
   BestDist = Dist;
   Best = Pos;
   const CNetObj_Character Cur = m_pClient->m_Snap.m_aCharacters[i].m_Cur;
   BestVel = vec2(Cur.m_VelX / 256.0f, Cur.m_VelY / 256.0f);
   Found = true;
  }
 }

 if(!Found) { m_AimTarget = Own; return; }

 vec2 Want = Best + BestVel * (BestDist / 800.0f) * (g_Config.m_ClAimPredict / 100.0f);
 const float A = g_Config.m_ClAimSmooth / 100.0f;
 m_AimTarget = m_AimTarget + (Want - m_AimTarget) * A;

 vec2 Dir = m_AimTarget - Own;
 if(length(Dir) > 380.0f)
  m_AimTarget = Own + normalize(Dir) * 380.0f;

 m_aInputs[m_CurrentInput].m_Input.m_TargetX = (int)m_AimTarget.x;
 m_aInputs[m_CurrentInput].m_Input.m_TargetY = (int)m_AimTarget.y;
 if(HookMode)
  m_aInputs[m_CurrentInput].m_Input.m_Hook = 1;
}
"""
    wr(c, s)
print("aim patched")
