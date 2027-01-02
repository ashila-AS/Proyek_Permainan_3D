using Godot;

public partial class MunculHalus : Control
{
	public override void _Ready()
	{
		PivotOffset = GetViewportRect().Size / 2;
		Modulate = new Color(1, 1, 1, 0);
		Scale = Vector2.One * 0.92f;

		var t = CreateTween().SetParallel();
		t.TweenProperty(this, "modulate:a", 1.0f, 0.35).SetDelay(0.25);
		t.TweenProperty(this, "scale", Vector2.One, 0.35).SetDelay(0.25)
			.SetTrans(Tween.TransitionType.Back).SetEase(Tween.EaseType.Out);
	}
}
