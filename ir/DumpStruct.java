import org.omg.sysml.interactive.SysMLInteractive;
import org.omg.sysml.interactive.SysMLInteractiveResult;
import org.omg.sysml.lang.sysml.*;

import java.nio.charset.StandardCharsets;
import java.nio.file.*;
import java.util.*;

/**
 * 结构导出（对照用）：把模型里的 需求 / 形参 / 约束名 / satisfy 关系，
 * 以一行一条的纯文本打印出来，供 Python 与 ir\room_booking.ir.json 对账。
 *
 * 与 DumpExpr 的区别：DumpExpr 试图渲染表达式体（失败，见 04 文档），
 * 本文件只取结构，不碰表达式，因此可以稳定用于一致性校验。
 *
 * 用法: java DumpStruct <model.sysml>
 */
public class DumpStruct {

    static void walk(Element e, List<Element> all) {
        all.add(e);
        for (Element c : e.getOwnedElement()) walk(c, all);
    }

    static String qn(Element e) {
        String q = e.getQualifiedName();
        if (q != null) return q;
        return e.getName() != null ? e.getName() : "?";
    }

    static String typeName(Type t) {
        if (t == null) return "?";
        String q = t.getQualifiedName();
        if (q != null) return q.substring(q.lastIndexOf("::") + 2);
        return t.getName() != null ? t.getName() : "?";
    }

    public static void main(String[] a) throws Exception {
        SysMLInteractive inst = SysMLInteractive.getInstance();
        inst.loadLibrary(System.getenv("SYSML_LIBRARIES"));
        String content = new String(Files.readAllBytes(Paths.get(a[0])), StandardCharsets.UTF_8);
        if (content.startsWith("\uFEFF")) content = content.substring(1);

        SysMLInteractiveResult res = inst.process(content, true);
        System.out.println("VALIDATE " + res.getSyntaxErrors().size() + " " + res.getSemanticErrors().size());

        List<Element> all = new ArrayList<>();
        walk(inst.getRootElement(), all);

        // ---------- 需求：形参 + 绑定的约束名 ----------
        for (Element e : all) {
            if (!(e instanceof RequirementDefinition)) continue;
            RequirementDefinition r = (RequirementDefinition) e;

            List<String> params = new ArrayList<>();
            for (Relationship rel : r.getOwnedRelationship())
                for (Element m : rel.getOwnedRelatedElement())
                    if (m instanceof Feature) {
                        Feature f = (Feature) m;
                        String fn = f.getName();
                        Type t = f.getType().isEmpty() ? null : f.getType().get(0);
                        String tn = typeName(t);
                        if (fn == null || "ConstraintCheck".equals(tn)) continue;
                        params.add(fn + ":" + tn);
                    }

            List<String> cs = new ArrayList<>();
            for (ConstraintUsage cu : r.getRequiredConstraint()) {
                List<Element> inner = new ArrayList<>();
                walk(cu, inner);
                for (Element x : inner) {
                    if (x instanceof InvocationExpression) {
                        Function fn = ((InvocationExpression) x).getFunction();
                        if (fn != null && fn.getName() != null) { cs.add(fn.getName()); break; }
                    }
                }
            }
            System.out.println("REQ|" + qn(r) + "|" + String.join(",", params) + "|" + String.join(",", cs));
        }

        // ---------- 约束定义：形参 ----------
        for (Element e : all) {
            if (!(e instanceof ConstraintDefinition) || e instanceof RequirementDefinition) continue;
            ConstraintDefinition c = (ConstraintDefinition) e;
            List<String> params = new ArrayList<>();
            for (Relationship rel : c.getOwnedRelationship())
                for (Element m : rel.getOwnedRelatedElement())
                    if (m instanceof Feature) {
                        Feature f = (Feature) m;
                        String fn = f.getName();
                        Type t = f.getType().isEmpty() ? null : f.getType().get(0);
                        String tn = typeName(t);
                        if (fn == null || "ConstraintCheck".equals(tn)) continue;
                        params.add(fn + ":" + tn);
                    }
            System.out.println("CDEF|" + qn(c) + "|" + String.join(",", params));
        }

        // ---------- satisfy 关系 ----------
        for (Element e : all) {
            if (!(e instanceof SatisfyRequirementUsage)) continue;
            SatisfyRequirementUsage s = (SatisfyRequirementUsage) e;
            RequirementUsage target = s.getSatisfiedRequirement();
            Namespace owner = s.getOwningNamespace();
            if (target == null || owner == null) continue;
            String on = owner.getName() != null ? "RoomBooking::" + owner.getName() : qn(owner);
            String tname = null;
            if (!s.getType().isEmpty()) tname = typeName(s.getType().get(0));
            if (tname == null) tname = target.getName();
            String tn = tname != null ? "RoomBooking::" + tname : qn(target);
            System.out.println("SAT|" + on + "|" + tn);
        }
        System.out.flush();
        System.exit(0);
    }
}
