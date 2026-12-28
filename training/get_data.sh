mkdir -p training/data; B=https://raw.githubusercontent.com/mrdoob/three.js/r160/examples/textures
for f in brick_diffuse.jpg hardwood2_diffuse.jpg terrain/grasslight-big.jpg floors/FloorsCheckerboard_S_Diffuse.jpg "758px-Canestra_di_frutta_(Caravaggio).jpg" lava/cloud.png water/Water_1_M_Normal.jpg uv_grid_opengl.jpg; do curl -fo "training/data/$(basename "$f")" "$B/$f"; done
