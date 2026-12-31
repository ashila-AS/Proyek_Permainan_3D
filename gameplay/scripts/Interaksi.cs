using Godot;

public partial class Interaksi : Area3D
{
	[Export]
	public float TinggiMeja = 0.98f;

	[Export]
	public float JarakMeja = 2.2f;

	private readonly string[] _namaSlot =
	{
		"Utara1",
		"Utara3",
		"Barat2"
	};

	private readonly string[] _namaPapan =
	{
		"Papan_KapakGenggam",
		"Papan_KapakPerimbas",
		"Papan_MataPanah"
	};

	private readonly SlotLukisan[] _slot = new SlotLukisan[3];
	private readonly Node3D[] _papan = new Node3D[3];
	private Node3D _meja;
	private Lukisan _dibawa;
	private Label _teks;
	private bool _mulai;
	private bool _selesai;

	public override void _Ready()
	{
		var lapisan = new CanvasLayer();
		AddChild(lapisan);

		_teks = new Label();
		_teks.HorizontalAlignment = HorizontalAlignment.Center;
		_teks.AutowrapMode = TextServer.AutowrapMode.WordSmart;
		_teks.AddThemeFontSizeOverride("font_size", 28);
		_teks.AddThemeConstantOverride("outline_size", 8);
		_teks.AddThemeColorOverride("font_outline_color", Colors.Black);
		lapisan.AddChild(_teks);
		_teks.SetAnchorsAndOffsetsPreset(Control.LayoutPreset.TopWide);
		_teks.OffsetTop = 30;

		Pesan("Amati semua lukisan, lalu tekan E di meja", Colors.White);
	}

	public override void _UnhandledInput(InputEvent e)
	{
		if (!e.IsActionPressed("interact"))
		{
			return;
		}

		if (_selesai || !Siapkan())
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
			AmbilDariSlot(slot);
		}
		else if (slot.Isi == null)
		{
			Taruh(slot);
		}
	}

	private void Pesan(string isi, Color warna)
	{
		_teks.Text = isi;
		_teks.Modulate = warna;
		GD.Print(isi);
	}

	private bool Siapkan()
	{
		Node akar = GetTree().CurrentScene;
		_meja = akar.FindChild("Meja", true, false) as Node3D;

		if (_meja == null)
		{
			Pesan("Node Meja tidak ditemukan", Colors.Red);
			return false;
		}

		for (int i = 0; i < 3; i++)
		{
			_slot[i] = akar.FindChild(_namaSlot[i], true, false) as SlotLukisan;
			_papan[i] = akar.FindChild(_namaPapan[i], true, false) as Node3D;

			if (_slot[i] == null || _papan[i] == null)
			{
				Pesan("Cek nama node: " + _namaSlot[i] + " / " + _namaPapan[i], Colors.Red);
				return false;
			}
		}

		return true;
	}

	private void Mulai()
	{
		for (int i = 0; i < 3; i++)
		{
			if (_slot[i].Isi == null)
			{
				Pesan("Slot masih kosong: " + _namaSlot[i], Colors.Red);
				return;
			}
		}

		// urutan di meja diacak dari urutan di dinding
		int[] urutan =
		{
			2,
			0,
			1
		};

		for (int i = 0; i < 3; i++)
		{
			Lukisan l = _slot[urutan[i]].Isi;
			l.BisaDiambil = true;
			l.Reparent(_meja, false);
			l.Position = new Vector3((i - 1) * 0.66f, TinggiMeja, 0);
			l.RotationDegrees = new Vector3(-90, 0, 0);
			l.Scale = Vector3.One * 0.38f;
		}

		foreach (Node3D papan in _papan)
		{
			papan.Visible = false;
		}

		_mulai = true;
		Pesan("Kembalikan 3 lukisan ke tempatnya", Colors.White);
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

	private void AmbilDariSlot(SlotLukisan slot)
	{
		if (slot.Isi != null && slot.Isi.BisaDiambil)
		{
			Bawa(slot.Isi);
		}
	}

	private void Bawa(Lukisan l)
	{
		_dibawa = l;
		Pindah(l, GetNode<Marker3D>("TitikBawa"));
		Pesan("Membawa lukisan, tekan E di tempatnya", Colors.White);
	}

	private void Taruh(SlotLukisan slot)
	{
		Lukisan l = _dibawa;
		Pindah(l, slot.Titik);
		_dibawa = null;

		bool benar = l.Id == slot.IdBenar;
		int jumlah = 0;

		for (int i = 0; i < 3; i++)
		{
			bool cocok = _slot[i].Isi != null && _slot[i].Isi.Id == _slot[i].IdBenar;

			if (cocok)
			{
				_slot[i].Isi.BisaDiambil = false;
				_papan[i].Visible = true;
				jumlah++;
			}
		}

		if (jumlah == 3)
		{
			_selesai = true;
			Pesan("LEVEL 1 SELESAI! Semua lukisan sudah kembali", Colors.Gold);
		}
		else if (benar)
		{
			Pesan("Benar! (" + jumlah + "/3)", Colors.LightGreen);
		}
		else
		{
			Pesan("Belum tepat. Tekan E untuk mengambilnya lagi (" + jumlah + "/3)", Colors.Orange);
		}
	}

	private void Pindah(Lukisan l, Node3D tujuan)
	{
		l.Reparent(tujuan, false);
		l.Position = Vector3.Zero;
		l.Rotation = Vector3.Zero;
		l.Scale = Vector3.One;
	}
}
