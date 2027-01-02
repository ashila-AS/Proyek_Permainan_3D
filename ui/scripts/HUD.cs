using Godot;

public partial class HUD : CanvasLayer
{
	private int _detikTerakhir;
	public override void _Ready()
	{
		AddToGroup("hud");
		SetHafalan(0);
		SetPatroli(0, 0);
		SetPetunjuk("");
		SetDibawa("");
	}

	public void SetHitungan(int terpasang, int total, int salah)
	{
		Teks("%Terpasang", $"TERPASANG {terpasang} / {total}");
	}

	public void SetHafalan(int detik)
	{
		Tampil("%TengahAtas", detik > 0);
		Teks("%Hafalan", $"Hafalkan tata letak · {detik}");
	}

	// total = 0 berarti level tanpa batas waktu
	public void SetPatroli(float sisa, float total)
	{
		Tampil("%KananAtas", total > 0);
		if (total <= 0) return;

		int s = Mathf.CeilToInt(Mathf.Max(0, sisa));
		Teks("%Patroli", $"PATROLI · {s / 60:00}:{s % 60:00}");
		
		if (s <= 10 && s > 0 && s != _detikTerakhir)
			GetTree().CallGroup("suara", "Detak");
		_detikTerakhir = s;

		var bar = GetNodeOrNull<ProgressBar>("%Bar") ?? GetNodeOrNull<ProgressBar>("%Progress");
		if (bar == null) return;
		bar.MaxValue = total;
		bar.Value = sisa;
		bar.SelfModulate = sisa <= 10 ? new Color(1, 0.4f, 0.4f) : Colors.White;
	}

	public void SetPetunjuk(string teks)
	{
		Teks("%Petunjuk", teks);
		Tampil("%Petunjuk", teks != "");
	}

	public void SetDibawa(string id)
	{
		Tampil("%KiriBawah", id != "");
		if (id != "") Teks("%Dibawa", $"DIBAWA\n{id.Replace('_', ' ')}");
	}

	// menyalin bentuk benda yang dibawa ke kotak kiri bawah
	public void SetModelDibawa(Node3D benda)
	{
		var dudukan = GetNodeOrNull<Node3D>("%Dudukan");
		var kamera = dudukan?.GetParent().GetNodeOrNull<Camera3D>("Kamera");
		if (kamera == null)
		{
			GD.PushWarning("HUD: %Dudukan atau Kamera tidak ditemukan");
			return;
		}

		foreach (var lama in dudukan.GetChildren()) lama.QueueFree();

		var daftar = benda.FindChildren("*", "MeshInstance3D", true, false);
		if (benda is MeshInstance3D) daftar.Add(benda);

		var balik = benda.GlobalTransform.AffineInverse();
		var batas = new Aabb();
		int jumlah = 0;

		foreach (var node in daftar)
		{
			var asli = (MeshInstance3D)node;
			if (asli.Mesh == null) continue;

			var salinan = new MeshInstance3D
			{
				Mesh = asli.Mesh,
				Transform = balik * asli.GlobalTransform,
				MaterialOverride = asli.MaterialOverride
			};
			for (int i = 0; i < asli.GetSurfaceOverrideMaterialCount(); i++)
				salinan.SetSurfaceOverrideMaterial(i, asli.GetSurfaceOverrideMaterial(i));
			dudukan.AddChild(salinan);

			var kotak = salinan.Transform * salinan.GetAabb();
			batas = jumlah == 0 ? kotak : batas.Merge(kotak);
			jumlah++;
		}

		GD.Print("HUD: mesh disalin = ", jumlah);
		if (jumlah == 0) return;

		float ukuran = batas.GetLongestAxisSize();
		kamera.Projection = Camera3D.ProjectionType.Orthogonal;
		kamera.Size = ukuran * 1.2f;
		kamera.Rotation = Vector3.Zero;
		kamera.Position = batas.GetCenter() + new Vector3(0, 0, ukuran * 2 + 1);
	}

	private void Teks(string node, string isi)
	{
		var label = GetNodeOrNull<Label>(node);
		if (label != null) label.Text = isi;
		else GD.PushWarning($"HUD: Label {node} tidak ditemukan");
	}

	private void Tampil(string node, bool terlihat)
	{
		var c = GetNodeOrNull<Control>(node);
		if (c != null) c.Visible = terlihat;
		else GD.PushWarning($"HUD: node {node} tidak ditemukan");
	}
}
