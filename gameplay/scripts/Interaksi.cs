using System;
using System.Collections.Generic;
using Godot;

// inti: mengenali ruangan, tombol E, ambil dan taruh
public partial class Interaksi : Area3D
{
	[Export]
	public float TinggiMeja = 0.96f;

	[Export]
	public float JarakMeja = 2.2f;

	public event Action LevelSelesai;
	public event Action LevelGagal;

	private readonly List<SlotLukisan> _target = new();
	private readonly Dictionary<SlotLukisan, Node3D> _papan = new();

	private Node _akarLevel;
	private int _level;
	private int _jumlah;

	private Node3D _meja;
	private Lukisan _dibawa;
	private Label _teks;
	private Label _jam;
	private bool _siap;
	private bool _mulai;
	private bool _selesai;

	public override void _Ready()
	{
		var lapisan = new CanvasLayer();
		AddChild(lapisan);

		_teks = BuatLabel(lapisan, 30);
		_jam = BuatLabel(lapisan, 75);

		CallDeferred(MethodName.Siapkan);
	}

	private void Siapkan()
	{
		Node akar = GetTree().CurrentScene;
		Node satu = Cari(akar, "Level1");
		Node dua = Cari(akar, "Level2");
		Node tiga = Cari(akar, "Level3");
		_akarLevel = satu ?? dua ?? tiga;

		// lobi dan aula tidak punya permainan
		if (_akarLevel == null)
		{
			return;
		}

		_meja = Cari(akar, "Meja") as Node3D;

		if (_meja == null)
		{
			Pesan("Node Meja tidak ditemukan", Colors.Red);
			return;
		}

		_siap = true;

		if (dua != null)
		{
			SiapkanLevel2();
		}
		else if (tiga != null)
		{
			SiapkanLevel3();
		}
		else
		{
			SiapkanLevel1();
		}
	}

	public override void _Process(double delta)
	{
		ProsesWaktu((float)delta);
	}

	public override void _UnhandledInput(InputEvent e)
	{
		if (!e.IsActionPressed("interact") || !_siap || _selesai)
		{
			return;
		}

		bool dekatMeja = GlobalPosition.DistanceTo(_meja.GlobalPosition) < JarakMeja;

		if (!_mulai)
		{
			// Level 2 dan 3 dimulai lewat tombol Start
			if (dekatMeja && _level == 1)
			{
				Mulai();
			}

			return;
		}

		if (dekatMeja)
		{
			if (_dibawa == null)
			{
				AmbilDariMeja();
			}
			else
			{
				KembalikanKeMeja();
			}

			return;
		}

		SlotLukisan slot = SlotTerdekat();

		if (slot == null)
		{
			return;
		}

		if (_dibawa == null)
		{
			if (slot.Isi != null && slot.Isi.BisaDiambil)
			{
				Bawa(slot.Isi);
			}
		}
		else if (slot.Isi == null)
		{
			Taruh(slot);
		}
	}

	private void Mulai()
	{
		Node akar = GetTree().CurrentScene;
		List<SlotLukisan> semua = SemuaSlotTerisi();

		foreach (SlotLukisan s in semua)
		{
			s.Isi.BisaDiambil = false;
		}

		Acak(semua);

		if (_level == 1)
		{
			PilihSlotLevel1(semua);
		}

		if (semua.Count < _jumlah)
		{
			Pesan("Slot terisi hanya " + semua.Count + " dari " + _jumlah, Colors.Red);
			return;
		}

		_target.Clear();
		_papan.Clear();

		for (int i = 0; i < _jumlah; i++)
		{
			SlotLukisan s = semua[i];
			_target.Add(s);

			Node3D papan = CariPapan(akar, s);

			if (papan != null)
			{
				papan.Visible = false;
				_papan[s] = papan;
			}
		}

		var urutan = new List<SlotLukisan>(_target);
		Acak(urutan);

		for (int i = 0; i < urutan.Count; i++)
		{
			Lukisan l = urutan[i].Isi;
			l.BisaDiambil = true;
			LetakkanDiMeja(l, i);
		}

		_mulai = true;
		Pesan("Kembalikan " + _jumlah + " benda ke tempatnya", Colors.White);
	}

	private void Taruh(SlotLukisan slot)
	{
		Lukisan l = _dibawa;
		Pindah(l, slot.Titik);
		_dibawa = null;

		if (_level == 1)
		{
			PeriksaLevel1(l, slot);
		}
		else
		{
			PeriksaTerisi();
		}
	}

	private void Bawa(Lukisan l)
	{
		_dibawa = l;
		Pindah(l, GetNode<Marker3D>("TitikBawa"));
		Pesan("Membawa benda, tekan E di tempatnya atau di meja", Colors.White);
	}

	private void AmbilDariMeja()
	{
		Lukisan dekat = null;
		float jarak = float.MaxValue;

		foreach (Node n in _meja.GetChildren())
		{
			if (n is not Lukisan l)
			{
				continue;
			}

			float d = GlobalPosition.DistanceTo(l.GlobalPosition);

			if (d < jarak)
			{
				jarak = d;
				dekat = l;
			}
		}

		if (dekat != null)
		{
			Bawa(dekat);
		}
	}

	private void KembalikanKeMeja()
	{
		for (int i = 0; i < _jumlah; i++)
		{
			if (TempatMejaKosong(i))
			{
				LetakkanDiMeja(_dibawa, i);
				_dibawa = null;
				Pesan("Benda diletakkan kembali di meja", Colors.White);
				return;
			}
		}
	}

	private bool TempatMejaKosong(int i)
	{
		foreach (Node n in _meja.GetChildren())
		{
			if (n is Lukisan l && l.Position.DistanceTo(PosisiMeja(i)) < 0.1f)
			{
				return false;
			}
		}

		return true;
	}

	private void LetakkanDiMeja(Lukisan l, int i)
	{
		l.Reparent(_meja, false);
		l.Position = PosisiMeja(i);

		if (_level == 1)
		{
			// lukisan ditidurkan
			l.RotationDegrees = new Vector3(-90, 0, 0);
			l.Scale = Vector3.One * 0.38f;
		}
		else
		{
			l.Rotation = Vector3.Zero;
			l.Scale = Vector3.One * (_level == 3 ? 0.6f : 1f);
		}
	}

	private Vector3 PosisiMeja(int i)
	{
		if (_level == 1)
		{
			return PosisiMejaLevel1(i);
		}

		return PosisiMejaBerdiri(i);
	}

	private void Pindah(Lukisan l, Node3D tujuan)
	{
		l.Reparent(tujuan, false);
		l.Position = Vector3.Zero;
		l.Rotation = Vector3.Zero;
		l.Scale = Vector3.One;
	}

	private SlotLukisan SlotTerdekat()
	{
		SlotLukisan dekat = null;
		float jarak = float.MaxValue;

		foreach (Area3D a in GetOverlappingAreas())
		{
			if (a is not SlotLukisan s)
			{
				continue;
			}

			float d = GlobalPosition.DistanceTo(s.GlobalPosition);

			if (d < jarak)
			{
				jarak = d;
				dekat = s;
			}
		}

		return dekat;
	}

	private List<SlotLukisan> SemuaSlotTerisi()
	{
		var daftar = new List<SlotLukisan>();

		foreach (Node n in GetTree().CurrentScene.FindChildren("*", "Area3D", true, false))
		{
			if (n is SlotLukisan s && s.Isi != null)
			{
				daftar.Add(s);
			}
		}

		return daftar;
	}

	private Node3D CariPapan(Node akar, SlotLukisan slot)
	{
		foreach (Node anak in slot.GetChildren())
		{
			if (anak is Node3D n && n.Name.ToString().StartsWith("Papan_"))
			{
				return n;
			}
		}

		string id = slot.IdBenar.Replace("_", "").ToLower();

		foreach (Node n in akar.FindChildren("Papan_*", "Node3D", true, false))
		{
			string nama = n.Name.ToString().Substring(6).Replace("_", "").ToLower();

			if (id.StartsWith(nama))
			{
				return (Node3D)n;
			}
		}

		return null;
	}

	private Node Cari(Node akar, string nama)
	{
		if (akar.Name == nama)
		{
			return akar;
		}

		return akar.FindChild(nama, true, false);
	}

	private void Acak(List<SlotLukisan> daftar)
	{
		for (int i = daftar.Count - 1; i > 0; i--)
		{
			int j = (int)(GD.Randi() % (uint)(i + 1));
			(daftar[i], daftar[j]) = (daftar[j], daftar[i]);
		}
	}

	private Label BuatLabel(CanvasLayer lapisan, float atas)
	{
		var label = new Label();
		label.HorizontalAlignment = HorizontalAlignment.Center;
		label.AddThemeFontSizeOverride("font_size", 28);
		label.AddThemeConstantOverride("outline_size", 8);
		label.AddThemeColorOverride("font_outline_color", Colors.Black);
		lapisan.AddChild(label);
		label.SetAnchorsAndOffsetsPreset(Control.LayoutPreset.TopWide);
		label.OffsetTop = atas;
		return label;
	}

	private void Pesan(string isi, Color warna)
	{
		_teks.Text = isi;
		_teks.Modulate = warna;
		GD.Print(isi);
	}
}
