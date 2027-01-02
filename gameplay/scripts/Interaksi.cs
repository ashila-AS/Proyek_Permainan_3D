using System;
using System.Collections.Generic;
using Godot;

public partial class Interaksi : Area3D
{
	[Export]
	public float TinggiMeja = 0.96f;

	[Export]
	public float JarakMeja = 2.2f;

	[Export]
	public float KecepatanPenjaga = 2.2f;

	private const string AsetPenjaga = "res://assets/Rainissa/glb/rangka_penjaga.glb";

	private readonly List<SlotLukisan> _target = new();
	private readonly Dictionary<SlotLukisan, Node3D> _papan = new();

	public event Action LevelSelesai;
	public event Action LevelGagal;

	private Node _akarLevel;
	private int _level = 1;
	private int _jumlah = 3;
	private float _sisaWaktu;
	private bool _pakaiWaktu;

	private Node3D _meja;
	private Node3D _penjaga;
	private Lukisan _dibawa;
	private Label _teks;
	private Label _jam;
	private bool _siap;
	private bool _mulai;
	private bool _selesai;
	private bool _tertangkap;

	public override void _Ready()
	{
		var lapisan = new CanvasLayer();
		AddChild(lapisan);

		_teks = BuatLabel(lapisan, 30);
		_jam = BuatLabel(lapisan, 75);

		CallDeferred(MethodName.Siapkan);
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

		if (dua != null)
		{
			_level = 2;
			_jumlah = 5;
			_sisaWaktu = 45;
			_pakaiWaktu = true;
		}
		else if (tiga != null)
		{
			_level = 3;
			_jumlah = 7;
			_sisaWaktu = 60;
			_pakaiWaktu = true;
		}

		_meja = Cari(akar, "Meja") as Node3D;

		if (_meja == null)
		{
			Pesan("Node Meja tidak ditemukan", Colors.Red);
			return;
		}

		_siap = true;
		Pesan("Amati semua benda, lalu tekan E di meja", Colors.White);
	}

	private Node Cari(Node akar, string nama)
	{
		if (akar.Name == nama)
		{
			return akar;
		}

		return akar.FindChild(nama, true, false);
	}

	public override void _Process(double delta)
	{
		if (_penjaga != null)
		{
			KejarPemain((float)delta);
			return;
		}

		if (!_mulai || _selesai || !_pakaiWaktu)
		{
			return;
		}

		_sisaWaktu -= (float)delta;
		_jam.Text = "Waktu: " + Mathf.CeilToInt(Mathf.Max(_sisaWaktu, 0));
		_jam.Modulate = _sisaWaktu <= 10 ? Colors.Red : Colors.White;

		if (_sisaWaktu <= 0)
		{
			_selesai = true;
			Pesan("Waktu habis! Penjaga datang!", Colors.Red);
			MunculkanPenjaga();
		}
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
			if (dekatMeja)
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
		var semua = new List<SlotLukisan>();

		foreach (Node n in akar.FindChildren("*", "Area3D", true, false))
		{
			if (n is SlotLukisan s && s.Isi != null)
			{
				s.Isi.BisaDiambil = false;
				semua.Add(s);
			}
		}

		Acak(semua);

		if (_level == 1)
		{
			semua.RemoveAll(s => s.Name != "Utara1" && s.Name != "Utara3" && s.Name != "Barat2");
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
			l.Reparent(_meja, false);
			TaruhDiMeja(l, i);
		}

		_mulai = true;
		Pesan("Kembalikan " + _jumlah + " benda ke tempatnya (0/" + _jumlah + ")", Colors.White);
	}

	private void Acak(List<SlotLukisan> daftar)
	{
		for (int i = daftar.Count - 1; i > 0; i--)
		{
			int j = (int)(GD.Randi() % (uint)(i + 1));
			(daftar[i], daftar[j]) = (daftar[j], daftar[i]);
		}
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

	private void TaruhDiMeja(Lukisan l, int i)
	{
		if (_level == 1)
		{
			l.Position = new Vector3((i - 1) * 0.66f, TinggiMeja, 0);
			l.RotationDegrees = new Vector3(-90, 0, 0);
			l.Scale = Vector3.One * 0.38f;
			return;
		}

		int depan = (_jumlah + 1) / 2;
		int baris = i < depan ? 0 : 1;
		int kolom = i < depan ? i : i - depan;
		int isiBaris = baris == 0 ? depan : _jumlah - depan;

		float x = (kolom - (isiBaris - 1) / 2f) * 0.5f;
		float z = baris == 0 ? 0.3f : -0.3f;

		l.Position = new Vector3(x, TinggiMeja, z);
		l.Rotation = Vector3.Zero;
		l.Scale = Vector3.One * (_level == 3 ? 0.6f : 1f);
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

	private void Bawa(Lukisan l)
	{
		_dibawa = l;
		Pindah(l, GetNode<Marker3D>("TitikBawa"));
		Pesan("Membawa benda, tekan E di tempatnya", Colors.White);
	}

	private void Taruh(SlotLukisan slot)
	{
		Lukisan l = _dibawa;
		Pindah(l, slot.Titik);
		_dibawa = null;

		bool benar = l.Id == slot.IdBenar;
		int cocok = 0;

		foreach (SlotLukisan s in _target)
		{
			if (s.Isi == null || s.Isi.Id != s.IdBenar)
			{
				continue;
			}

			s.Isi.BisaDiambil = false;
			cocok++;

			if (_papan.ContainsKey(s))
			{
				_papan[s].Visible = true;
			}
		}

		string hitung = " (" + cocok + "/" + _jumlah + ")";

		if (cocok == _jumlah)
		{
			_selesai = true;
			Pesan("LEVEL " + _level + " SELESAI!", Colors.Gold);
			LevelSelesai?.Invoke();
		}
		else if (benar)
		{
			Pesan("Benar!" + hitung, Colors.LightGreen);
		}
		else
		{
			Pesan("Belum tepat, tekan E untuk mengambil lagi" + hitung, Colors.Orange);
		}
	}

	private void Pindah(Lukisan l, Node3D tujuan)
	{
		l.Reparent(tujuan, false);
		l.Position = Vector3.Zero;
		l.Rotation = Vector3.Zero;
		l.Scale = Vector3.One;
	}

	private void MunculkanPenjaga()
	{
		var aset = GD.Load<PackedScene>(AsetPenjaga);

		if (aset == null)
		{
			Pesan("Aset penjaga tidak ditemukan", Colors.Red);
			return;
		}

		_penjaga = aset.Instantiate<Node3D>();
		_akarLevel.AddChild(_penjaga);
		_penjaga.GlobalPosition = new Vector3(0, 0, 4.4f);
	}

	private void KejarPemain(float delta)
	{
		if (_tertangkap)
		{
			return;
		}

		Vector3 tujuan = GlobalPosition;
		tujuan.Y = 0;

		if (_penjaga.GlobalPosition.DistanceTo(tujuan) < 1.0f)
		{
			_tertangkap = true;
			Pesan("Tertangkap! Level diulang...", Colors.Red);
			GetTree().CreateTimer(3).Timeout += Ulangi;
			return;
		}

		_penjaga.LookAt(tujuan, Vector3.Up, true);
		_penjaga.GlobalPosition = _penjaga.GlobalPosition.MoveToward(tujuan, KecepatanPenjaga * delta);
	}

	private void Ulangi()
	{
		if (LevelGagal != null)
		{
			LevelGagal.Invoke();
		}
		else
		{
			GetTree().ReloadCurrentScene();
		}
	}

	private void Pesan(string isi, Color warna)
	{
		_teks.Text = isi;
		_teks.Modulate = warna;
		GD.Print(isi);
	}
}
