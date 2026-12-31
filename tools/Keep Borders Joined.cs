// Keeps the thin borders of Mental Omega Extra Tiles joined up while you edit.
// The editor redraws an outline when you paint, but not when you delete part of it or paint another colour over it.
// Run this once after opening a map. It works until you open another map or close the editor.
using Microsoft.Xna.Framework;
using Rampastring.Tools;
using Rampastring.XNAUI;
using Rampastring.XNAUI.XNAControls;
using System;
using System.Collections.Generic;
using System.Linq;
using MapEditorLibrary;
using MapEditorLibrary.GameMath;
using MapEditorLibrary.Models;
using TSMapEditor.Scripts;
using TSMapEditor.UI;
using TSMapEditor.UI.Controls;
using TSMapEditor.UI.Windows;

namespace WAEScript
{
    public class KeepBordersJoinedScript
    {
        private const string Prefix = "MOBORDER_";

        // Clockwise from the upper right edge, like the bits of ConnectsTo from the highest down.
        private static readonly Point2D[] Around =
        {
            new Point2D(0, -1), new Point2D(1, -1), new Point2D(1, 0), new Point2D(1, 1),
            new Point2D(0, 1), new Point2D(-1, 1), new Point2D(-1, 0), new Point2D(-1, -1)
        };

        private class Watcher : GameComponent
        {
            private readonly ScriptDependencies editor;
            private readonly Dictionary<(int, int), int> styles = new Dictionary<(int, int), int>(); // overlay, frame: style
            private readonly List<int[]> frames = new List<int[]>();                                 // per style, by neighbours
            private Dictionary<Point2D, (int Style, int Frame)> before;
            private int revision;

            public Watcher(ScriptDependencies editor) : base(editor.WindowManager.Game)
            {
                this.editor = editor;
                foreach (var type in editor.Map.EditorConfig.ConnectedOverlays.Where(t => t.Name.StartsWith(Prefix)))
                {
                    var byNeighbours = new int[256];
                    foreach (var frame in type.Frames)
                    {
                        byNeighbours[frame.ConnectsTo] = frame.FrameIndex;
                        styles[(frame.OverlayType.Index, frame.FrameIndex)] = frames.Count;
                    }

                    frames.Add(byNeighbours);
                }

                revision = editor.CursorActionTarget.MutationManager.Revision;
                before = Read();
            }

            public bool HasStyles => frames.Count > 0;

            private Dictionary<Point2D, (int Style, int Frame)> Read()
            {
                var found = new Dictionary<Point2D, (int, int)>();
                editor.Map.DoForAllValidTiles(cell =>
                {
                    var overlay = cell.Overlay;
                    if (overlay?.OverlayType != null && styles.TryGetValue((overlay.OverlayType.Index, overlay.FrameIndex), out int style))
                        found[cell.CoordsToPoint()] = (style, overlay.FrameIndex);
                });
                return found;
            }

            private int Joined(Dictionary<Point2D, (int Style, int Frame)> cells, Point2D at, int style)
            {
                int neighbours = 0;
                for (int i = 0; i < 8; i++)
                {
                    if (cells.TryGetValue(at + Around[i], out var other) && other.Style == style)
                        neighbours |= 128 >> i;
                }

                return frames[style][neighbours];
            }

            private void Set(Dictionary<Point2D, (int Style, int Frame)> cells, Point2D at, int frame)
            {
                var border = cells[at];
                if (border.Frame == frame)
                    return;

                cells[at] = (border.Style, frame);
                editor.Map.GetTile(at).Overlay.FrameIndex = frame;
                editor.CursorActionTarget.AddRefreshPoint(at, 1);
            }

            public void JoinAll()
            {
                before = Read();
                foreach (var at in before.Keys.ToList())
                    Set(before, at, Joined(before, at, before[at].Style));
            }

            public override void Update(GameTime gameTime)
            {
                int now = editor.CursorActionTarget.MutationManager.Revision;
                if (now == revision)
                    return;

                revision = now;
                var after = Read();
                int Style(Dictionary<Point2D, (int Style, int Frame)> cells, Point2D at) => cells.TryGetValue(at, out var b) ? b.Style : -1;
                var changed = before.Keys.Union(after.Keys).Where(at => Style(before, at) != Style(after, at)).ToList();
                foreach (var at in changed.SelectMany(at => Around.Select(step => at + step)).Distinct().ToList())
                {
                    // Lines placed by hand did not follow their neighbours before either. Leave those alone.
                    if (Style(after, at) >= 0 && Style(before, at) == Style(after, at)
                        && before[at].Frame == Joined(before, at, before[at].Style))
                        Set(after, at, Joined(after, at, after[at].Style));
                }

                before = after;
            }
        }

        public int ApiVersion { get; } = 2;

        public ScriptDependencies ScriptDependencies { get; set; }

        public void Perform()
        {
            var windows = ScriptDependencies.WindowManager;
            var watcher = new Watcher(ScriptDependencies);
            if (!watcher.HasStyles)
            {
                EditorMessageBox.Show(windows, "No borders found", "Copy ConnectedOverlays.ini to the editor's Config folder first.", MessageBoxButtons.OK);
                return;
            }

            windows.Game.Components.Add(watcher);
            var question = EditorMessageBox.Show(windows, "Borders stay joined now",
                "Also redraw the borders that are already on this map?" + Environment.NewLine + Environment.NewLine +
                "Choose No if you placed single lines by hand.", MessageBoxButtons.YesNo);
            question.YesClickedAction = _ => watcher.JoinAll();
        }
    }
}
